from collections import OrderedDict
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID, uuid4

from app.core.errors import AgentError
from app.schemas.matching import SearchReport
from app.schemas.resume import ResumeProfile


class MemoryStore:
    """Keep the last 100 parsed resumes and the most recently completed search."""

    def __init__(self) -> None:
        self.resumes: OrderedDict[UUID, ResumeProfile] = OrderedDict()
        self.latest: SearchReport | None = None

    def save_resume(self, profile: ResumeProfile) -> UUID:
        identifier = uuid4()
        self.resumes[identifier] = profile
        if len(self.resumes) > 100:
            self.resumes.popitem(last=False)
        return identifier

    def get_resume(self, identifier: UUID) -> ResumeProfile:
        if identifier not in self.resumes:
            raise AgentError("Resume identifier was not found.", 404)
        return self.resumes[identifier]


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
