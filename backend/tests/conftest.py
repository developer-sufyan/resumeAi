from pathlib import Path
from typing import TypeVar

import pymupdf
import pytest
from pydantic import BaseModel

from app.core.config import Settings
from app.core.llm import OpenRouter
from app.schemas.job import QueryList, SearchQuery
from app.schemas.resume import Experience, ResumeProfile

Output = TypeVar("Output", bound=BaseModel)


@pytest.fixture
def sample_path(tmp_path: Path) -> Path:
    # Keep tests independent of the user's resume file.
    path = tmp_path / "sample_resume.pdf"
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), "Ayesha Khan\nBackend Engineer\nPython, FastAPI, PostgreSQL")
        document.save(path)
    return path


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
