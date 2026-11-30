from typing import TypedDict

from app.core.errors import AgentError
from app.schemas.job import Job, PlatformResult, SearchQuery
from app.schemas.matching import Match, SearchReport
from app.schemas.resume import ResumeProfile


class AgentState(TypedDict, total=False):
    pdf: bytes
    text: str
    profile: ResumeProfile
    queries: list[SearchQuery]
    platforms: list[PlatformResult]
    jobs: list[Job]
    supplied_jobs: list[Job]
    matches: list[Match]
    warnings: list[str]
    require_ai: bool
    report: SearchReport
    error: AgentError


def has_error(state: AgentState) -> bool:
    return "error" in state
