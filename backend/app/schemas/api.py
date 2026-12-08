from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.schemas.job import PostingInput, SearchQuery
from app.schemas.resume import ResumeProfile


class Health(BaseModel):
    status: str = "ok"
    llm_configured: bool


class ResumeAnalysis(BaseModel):
    resume_id: UUID
    profile: ResumeProfile
    filename: str | None = None


class SearchRequest(BaseModel):
    profile: ResumeProfile | None = None
    resume_id: UUID | None = None
    queries: list[SearchQuery] = Field(default_factory=list, max_length=10)
    jobs: list[PostingInput] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def require_one_candidate(self) -> "SearchRequest":
        if (self.profile is None) == (self.resume_id is None):
            raise ValueError("Provide exactly one of profile or resume_id.")
        return self
