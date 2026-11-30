from pathlib import Path
from typing import TypeVar

import pytest
from pydantic import BaseModel

from app.core.config import ROOT, Settings
from app.core.llm import OpenRouter
from app.schemas.job import QueryList, SearchQuery
from app.schemas.resume import Experience, ResumeProfile

Output = TypeVar("Output", bound=BaseModel)


@pytest.fixture
def sample_path() -> Path:
    return ROOT / "data/resumes/sample_resume.pdf"


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key=None, openrouter_model="")


class FakeLLM(OpenRouter):
    async def structured(self, schema: type[Output], instruction: str, data: str) -> Output:
        if schema is ResumeProfile:
            assert "Ayesha Khan" in data
            result = ResumeProfile(
                full_name="Ayesha Khan", email="ayesha.khan@example.com",
                location="Lahore", skills=["Python", "FastAPI", "Postgres"],
                experience=[Experience(title="Backend Engineer", company="Example Systems")],
                years_of_experience=4,
            )
        else:
            assert schema is QueryList
            assert "ayesha.khan@example.com" not in data
            result = QueryList(queries=[SearchQuery(keywords="Python Backend Engineer", location="Lahore")])
        return schema.model_validate(result.model_dump())


@pytest.fixture
def llm(settings: Settings) -> OpenRouter:
    return FakeLLM(settings)
