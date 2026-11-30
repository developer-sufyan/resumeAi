from typing import Literal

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
