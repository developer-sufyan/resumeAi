from datetime import UTC, datetime

from pydantic import BaseModel, Field

from app.schemas.job import Job, PlatformResult, SearchQuery
from app.schemas.resume import ResumeProfile


class Match(BaseModel):
    job: Job
    score: float = Field(ge=0, le=100)
    matching_skills: list[str]
    missing_skills: list[str]
    relevant_experience: list[str]
    concerns: list[str]
    recommendation: str
    factors: dict[str, float]


class SearchReport(BaseModel):
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    queries: list[SearchQuery]
    platforms: list[PlatformResult]
    matches: list[Match]
    warnings: list[str] = Field(default_factory=list)


class AgentReport(SearchReport):
    profile: ResumeProfile
