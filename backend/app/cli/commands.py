import argparse
import asyncio
from pathlib import Path
from typing import Annotated

from pydantic import Field, TypeAdapter, ValidationError
from rich.console import Console
from rich.json import JSON
from rich.prompt import Prompt
from rich.table import Table
from rich.text import Text

from app.agents.graph import JobAgent
from app.core.config import ROOT, Settings, get_settings
from app.core.errors import AgentError
from app.core.logging import configure_logging
from app.schemas.job import PostingInput
from app.schemas.matching import SearchReport
from app.schemas.resume import ResumeProfile
from app.services.storage import save_report

DEFAULT_RESUME = ROOT / "data/resumes/sample_resume.pdf"
RESULTS = ROOT / "data/results/latest.json"
POSTINGS = TypeAdapter(Annotated[list[PostingInput], Field(max_length=100)])


def read_resume(path: Path, settings: Settings) -> bytes:
    with path.open("rb") as source:
        return source.read(settings.max_pdf_bytes + 1)


def show_report(console: Console, report: SearchReport, limit: int, *, saved: bool = False) -> None:
    console.print(f"[bold]{'Saved results' if saved else 'Search results'}[/bold]")
    for warning in report.warnings:
        console.print(Text(warning, style="yellow"))
    for query in report.queries:
        console.print(Text(f"Query: {query.keywords} | {query.location}"))
    platforms = Table("Platform", "Status", "Search link or status")
    for result in report.platforms:
        details = [result.message] if result.message else []
        details.extend(f"{link.query.keywords} ({link.query.location}) — {link.url}" for link in result.links)
        platforms.add_row(result.platform, result.status, Text("\n".join(details)))
    if report.platforms:
        console.print(platforms)
    if not report.matches:
        console.print("No listings available to rank.")
        return
    matches = Table("Score", "Job", "Company", "Source", "Evidence", "URL")
    for match in report.matches[:limit]:
        explanation = "\n".join([match.recommendation, *match.concerns])
        matches.add_row(
            f"{match.score:g}", Text(match.job.title), Text(match.job.company or "Unknown"),
            Text(f"{match.job.platform} ({match.job.source})"), Text(explanation),
            Text(str(match.job.url)),
        )
    console.print(matches)


async def execute(args: argparse.Namespace, settings: Settings, console: Console) -> int:
    agent = JobAgent(settings)
    profile: ResumeProfile | None = None
    while True:
        action = "3"
        if args.menu:
            console.print(
                "\n1. Analyze Resume\n2. Search Jobs\n3. Run Complete AI Agent\n"
                "4. View Latest Results\n5. Exit"
            )
            try:
                action = Prompt.ask("Choose", choices=["1", "2", "3", "4", "5"], console=console)
            except (EOFError, KeyboardInterrupt):
                return 0
        if action == "5":
            return 0
        try:
            if action == "4":
                show_report(console, SearchReport.model_validate_json(RESULTS.read_bytes()),
                            settings.cli_result_limit, saved=True)
                continue
            if action in {"1", "2"} and (profile is None or action == "1"):
                with console.status("Analyzing resume…"):
                    profile = await agent.analyze(read_resume(args.resume, settings))
                console.print(JSON(profile.model_dump_json()))
            if action != "1":
                jobs = POSTINGS.validate_json(args.jobs.read_bytes()) if args.jobs else []
                with console.status("Generating queries and ranking available listings…"):
                    if action == "2":
                        report = await agent.search(profile, jobs=jobs)
                    else:
                        complete = await agent.run(read_resume(args.resume, settings), jobs)
                        profile = complete.profile
                        console.print(JSON(profile.model_dump_json()))
                        report = SearchReport.model_validate(complete.model_dump(exclude={"profile"}))
                    save_report(RESULTS, report)
                show_report(console, report, settings.cli_result_limit)
        except (AgentError, OSError, ValidationError) as exc:
            message = "Invalid job postings or saved report." if isinstance(exc, ValidationError) else str(exc)
            console.print(Text(message, style="red"))
            if not args.menu:
                return 1
        if not args.menu:
            return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AI Resume & Job Search Agent")
    parser.add_argument("--resume", type=Path, default=DEFAULT_RESUME, help="PDF resume")
    parser.add_argument("--jobs", type=Path, help="Optional JSON array of manually collected postings")
    parser.add_argument("--menu", action="store_true", help="Open the interactive menu")
    args = parser.parse_args()
    configure_logging()
    return asyncio.run(execute(args, get_settings(), Console()))
