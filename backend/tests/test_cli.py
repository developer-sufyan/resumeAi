import argparse
import asyncio
from pathlib import Path

import pytest
from rich.console import Console

from app.agents.graph import JobAgent
from app.cli import commands
from app.core.config import Settings
from app.core.llm import OpenRouter


def test_cli_complete_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, settings: Settings,
    llm: OpenRouter, sample_path: Path,
) -> None:
    results = tmp_path / "latest.json"
    jobs = tmp_path / "jobs.json"
    jobs.write_text(
        '[{"title":"Backend Engineer","url":"https://example.com/job","required_skills":["Python"]}]',
        encoding="utf-8",
    )
    monkeypatch.setattr(commands, "JobAgent", lambda config: JobAgent(config, llm=llm))
    monkeypatch.setattr(commands, "RESULTS", results)
    args = argparse.Namespace(resume=sample_path, menu=False, jobs=jobs)
    console = Console(record=True, width=130)
    assert asyncio.run(commands.execute(args, settings, console)) == 0
    output = console.export_text()
    assert "Ayesha Khan" in output
    assert "Search results" in output
    assert "Backend Engineer" in output
    assert "National Jobs Portal" in output
    assert results.is_file()
