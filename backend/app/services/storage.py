from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Protocol
from uuid import UUID, uuid4

from app.core.errors import AgentError
from app.schemas.job import SearchQuery
from app.schemas.matching import SearchReport
from app.schemas.resume import ResumeProfile
from app.utils.text_cleaner import normalized


@dataclass(frozen=True)
class StoredResume:
    resume_id: UUID
    profile: ResumeProfile
    filename: str
    queries: list[SearchQuery]
    active_queries: list[SearchQuery]

def merge_queries(new: list[SearchQuery], previous: list[SearchQuery]) -> list[SearchQuery]:
    unique: dict[tuple[str, str], SearchQuery] = {}
    for query in [*new, *previous]:
        key = normalized(query.keywords), normalized(query.location)
        unique.setdefault(key, query)
    return list(unique.values())


class ResumeStore(Protocol):
    async def save_resume(
        self, profile: ResumeProfile, filename: str, queries: list[SearchQuery],
        resume_id: UUID | None = None, report: SearchReport | None = None,
    ) -> StoredResume: ...

    async def get_resume(self, resume_id: UUID) -> StoredResume: ...

    async def save_search(self, report: SearchReport, resume_id: UUID | None = None) -> None: ...

    async def latest_search(self, resume_id: UUID | None = None) -> SearchReport | None: ...


class MemoryStore:
    """Temporary storage for running without a configured database."""

    def __init__(self) -> None:
        self.resumes: OrderedDict[UUID, StoredResume] = OrderedDict()
        self.reports: dict[UUID | None, SearchReport] = {}

    async def save_resume(
        self, profile: ResumeProfile, filename: str, queries: list[SearchQuery],
        resume_id: UUID | None = None, report: SearchReport | None = None,
    ) -> StoredResume:
        identifier = resume_id or uuid4()
        prior = self.resumes.get(identifier)
        active = merge_queries(queries, [])
        record = StoredResume(identifier, profile, filename, merge_queries(active, prior.queries if prior else []), active)
        self.resumes[identifier] = record
        self.resumes.move_to_end(identifier)
        if len(self.resumes) > 100:
            expired, _ = self.resumes.popitem(last=False)
            self.reports.pop(expired, None)
        if report is not None:
            await self.save_search(report, identifier)
        return record

    async def get_resume(self, resume_id: UUID) -> StoredResume:
        if resume_id not in self.resumes:
            raise AgentError("Resume identifier was not found.", 404)
        return self.resumes[resume_id]

    async def save_search(self, report: SearchReport, resume_id: UUID | None = None) -> None:
        self.reports[resume_id] = report
        self.reports[None] = report

    async def latest_search(self, resume_id: UUID | None = None) -> SearchReport | None:
        return self.reports.get(resume_id)


def save_report(path: Path, report: SearchReport) -> None:
    """Publish a complete CLI report with atomic replacement."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False, suffix=".tmp"
    ) as temporary:
        temp_path = Path(temporary.name)
        try:
            temporary.write(report.model_dump_json(indent=2))
            temporary.close()
            temp_path.replace(path)
        finally:
            temporary.close()
            temp_path.unlink(missing_ok=True)
