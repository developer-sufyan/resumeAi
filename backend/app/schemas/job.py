from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class SearchQuery(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    keywords: str = Field(min_length=1, max_length=100)
    location: str = Field(default="Pakistan", min_length=1, max_length=80)


class QueryList(BaseModel):
    queries: list[SearchQuery]


class SearchLink(BaseModel):
    query: SearchQuery
    url: HttpUrl
    label: str | None = None


class Job(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    platform: str = Field(min_length=1)
    title: str = Field(min_length=1)
    url: HttpUrl
    company: str | None = None
    location: str | None = None
    description: str = ""
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_years: float | None = Field(None, ge=0)
    education_requirement: str | None = None
    remote: bool | None = None
    external_id: str | None = None
    job_id: str | None = None
    source_job_id: str | None = None
    job_url: HttpUrl | None = None
    application_url: HttpUrl | None = None
    application_type: Literal["direct", "job_page", "unknown"] = "unknown"
    requires_login: bool | None = None
    required_documents: list[str] = Field(default_factory=list)
    application_status: Literal["not_started"] = "not_started"
    salary: dict[str, Any] | None = None
    salary_min: float | None = Field(None, ge=0)
    salary_max: float | None = Field(None, ge=0)
    salary_currency: str | None = None
    last_verified_at: datetime | None = None
    is_active: bool | None = None
    employment_type: str | None = None
    experience_level: str | None = None
    work_mode: str | None = None
    posted_at: datetime | None = None
    source: Literal["live", "cached", "fixture", "manual"] = "live"


class PostingInput(Job):
    platform: str = Field(default="User-provided", min_length=1)
    source: Literal["manual"] = "manual"


class PlatformResult(BaseModel):
    platform: str
    status: Literal["live", "cached", "manual", "error"]
    jobs: list[Job] = Field(default_factory=list)
    links: list[SearchLink] = Field(default_factory=list)
    message: str | None = None
