import asyncio
import json
import os
from uuid import UUID, uuid4

import pymupdf
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.agents.graph import JobAgent
from app.core.llm import OpenRouter
from app.main import create_app
from app.schemas.job import QueryList, SearchQuery
from app.schemas.resume import ResumeProfile


class FixtureModel(OpenRouter):
    async def structured(self, schema, instruction, data):
        if schema is ResumeProfile:
            title = "Frontend Developer" if "Frontend" in data else "Software Engineer"
            return ResumeProfile(preferences={"job_titles": [title]})
        title = json.loads(data)["preferences"]["job_titles"][0]
        return QueryList(queries=[
            SearchQuery(keywords=title),
            SearchQuery(keywords="Junior Python Developer" if "Frontend" in title else "junior python developer"),
        ])


def pdf(title):
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), title)
        return doc.tobytes()


@pytest.mark.parametrize("postgres", [False, True], ids=["memory", "postgres"])
def test_resume_replacement_reuses_identifier_and_merges_queries(settings, postgres):
    if postgres:
        dsn = os.getenv("TEST_DATABASE_URL")
        if not dsn:
            pytest.skip("TEST_DATABASE_URL is not configured")
        settings = settings.model_copy(update={"database_url": SecretStr(dsn)})

    identifier = str(uuid4())
    model = FixtureModel(settings)
    app = create_app(settings, JobAgent(settings, llm=model))
    with TestClient(app) as first:
        for role, filename in [("Software Engineer", "first.pdf"), ("Frontend Developer", "updated.pdf")]:
            result = first.post("/api/v1/agent/run", data={"resume_id": identifier},
                                files={"file": (filename, pdf(role), "application/pdf")})
            assert result.status_code == 200, result.text
            assert result.json()["resume_id"] == identifier

    # A fresh app instance uses a fresh store and database connection.
    if postgres:
        app = create_app(settings, JobAgent(settings))
    with TestClient(app) as second:
        persisted = second.get(f"/api/v1/resume/{identifier}")
        assert persisted.status_code == 200, persisted.text
        assert persisted.json()["filename"] == "updated.pdf"
        assert persisted.json()["profile"]["preferences"]["job_titles"] == ["Frontend Developer"]
        search = second.post("/api/v1/jobs/search", json={"resume_id": identifier})
        assert search.status_code == 200, search.text
        titles = [query["keywords"].casefold() for query in search.json()["queries"]]
        assert titles == ["frontend developer"]
        record = asyncio.run(app.state.store.get_resume(UUID(identifier)))
        assert {query.keywords.casefold() for query in record.queries} == {"frontend developer", "software engineer"}
        assert second.get("/api/v1/jobs/results", params={"resume_id": identifier}).json() == search.json()
