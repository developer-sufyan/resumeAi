from datetime import UTC, datetime

from pydantic import BaseModel, Field, computed_field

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

    @computed_field
    @property
    def classification(self) -> str:
        if self.score >= 80:
            return "Strong Match"
        if self.score >= 65:
            return "Good Match"
        if self.score >= 50:
            return "Potential Match"
        return "Low Match"


class QueryOutcome(BaseModel):
    query: SearchQuery
    relevant_matches: int


class SearchMetrics(BaseModel):
    discovered: int
    unique: int
    relevant: int
    duplicates_removed: int
    query_outcomes: list[QueryOutcome]


class SearchReport(BaseModel):
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    queries: list[SearchQuery]
    platforms: list[PlatformResult]
    matches: list[Match]
    metrics: SearchMetrics | None = None
    warnings: list[str] = Field(default_factory=list)


class AgentReport(SearchReport):
    profile: ResumeProfile
