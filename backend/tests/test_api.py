import json
from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient

from app.agents.graph import JobAgent
from app.core.config import Settings
from app.core.llm import OpenRouter
from app.schemas.job import Job, PlatformResult, QueryList, SearchQuery
from app.schemas.resume import ResumeProfile
from app.tools.job_platforms.base import BaseJobAdapter
from app.main import create_app
from app.tools.job_platforms.indeed import IndeedAdapter
from app.tools.job_platforms.linkedin import LinkedInAdapter

POSTING = {
    "title": "Backend Engineer", "url": "https://example.com/job", "company": "Example",
    "location": "Lahore", "required_skills": ["Python"],
}


def test_health_docs_and_missing_results(settings: Settings) -> None:
    with TestClient(create_app(settings, JobAgent(settings, adapters=[IndeedAdapter(), LinkedInAdapter()]))) as client:
        assert client.get("/api/v1/health").json() == {"status": "ok", "llm_configured": False}
        assert client.get("/docs").status_code == 200
        assert set(client.get("/openapi.json").json()["paths"]) == {
            "/api/v1/health", "/api/v1/resume/analyze", "/api/v1/resume/{resume_id}", "/api/v1/jobs/search",
            "/api/v1/agent/run", "/api/v1/jobs/results",
        }
        assert client.get("/api/v1/jobs/results").status_code == 404


def test_analyze_search_and_complete_agent(
    settings: Settings, llm: OpenRouter, sample_path: Path,
) -> None:
    with TestClient(create_app(settings, JobAgent(settings, llm=llm, adapters=[IndeedAdapter(), LinkedInAdapter()]))) as client:
        files = {"file": ("sample.pdf", sample_path.read_bytes(), "application/pdf")}
        analyzed = client.post("/api/v1/resume/analyze", files=files)
        assert analyzed.status_code == 200, analyzed.text
        resume_id = analyzed.json()["resume_id"]
        result = client.post("/api/v1/jobs/search", json={
            "resume_id": resume_id, "jobs": [POSTING, POSTING],
        })
        assert result.status_code == 200, result.text
        assert len(result.json()["matches"]) == 1
        assert result.json()["matches"][0]["job"]["source"] == "manual"
        assert client.get("/api/v1/jobs/results").json() == result.json()

        complete = client.post("/api/v1/agent/run", files=files, data={"jobs": json.dumps([POSTING])})
        assert complete.status_code == 200, complete.text
        assert complete.json()["profile"]["full_name"] == "Ayesha Khan"
        assert complete.json()["queries"][0]["keywords"] == "Python Backend Engineer"
        assert complete.json()["matches"][0]["score"] == 100
        assert len(complete.json()["platforms"]) == 2
        assert "profile" not in client.get("/api/v1/jobs/results").json()


def test_validation_and_offline_search(settings: Settings, sample_path: Path) -> None:
    with TestClient(create_app(settings, JobAgent(settings, adapters=[IndeedAdapter(), LinkedInAdapter()]))) as client:
        assert client.post("/api/v1/resume/analyze", files={"file": ("x.pdf", b"not a PDF")}).status_code == 415
        assert client.post("/api/v1/agent/run", files={"file": ("x.pdf", sample_path.read_bytes())}).status_code == 503
        assert client.post("/api/v1/jobs/search", json={}).status_code == 422
        assert client.post("/api/v1/jobs/search", json={
            "resume_id": "00000000-0000-0000-0000-000000000000",
        }).status_code == 404
        manual = client.post("/api/v1/jobs/search", json={
            "profile": {"skills": ["Python"]}, "jobs": [POSTING],
        })
        assert manual.status_code == 200
        assert manual.json()["queries"][0]["keywords"] == "Python"
        assert manual.json()["warnings"]
    with TestClient(create_app(settings.model_copy(update={"max_pdf_bytes": 10}))) as client:
        assert client.post("/api/v1/resume/analyze", files={"file": ("x.pdf", sample_path.read_bytes())}).status_code == 413


def test_replaced_pdf_searches_its_own_profile_and_returns_over_100_jobs(settings: Settings) -> None:
    class TestModel(OpenRouter):
        async def structured(self, schema, instruction, data):
            if schema is ResumeProfile:
                role = "Backend Engineer" if "Backend Engineer" in data else "HR Assistant"
                return ResumeProfile(preferences={"job_titles": [role]})
            assert schema is QueryList
            role = json.loads(data)["preferences"]["job_titles"][0]
            return QueryList(queries=[SearchQuery(keywords=role)])

    class TestFeed(BaseJobAdapter):
        def __init__(self, name):
            self.name = name

        async def search(self, queries, client):
            role = queries[0].keywords
            return PlatformResult(platform=self.name, status="live", jobs=[
                Job(title=f"{role} {index}", platform=self.name, source="fixture",
                    url=f"https://example.org/{self.name}/{index}", location="Pakistan")
                for index in range(53)
            ])

    def pdf(role):
        with pymupdf.open() as document:
            page = document.new_page()
            page.insert_text((72, 72), role)
            return document.tobytes()

    agent = JobAgent(settings, llm=TestModel(settings), adapters=[TestFeed("a"), TestFeed("b")])
    with TestClient(create_app(settings, agent)) as client:
        ids = []
        for role in ("Backend Engineer", "HR Assistant"):
            response = client.post("/api/v1/agent/run", files={"file": ("resume.pdf", pdf(role))})
            assert response.status_code == 200, response.text
            data = response.json()
            ids.append(data["resume_id"])
            assert data["queries"][0]["keywords"] == role
            assert len(data["matches"]) == 106
            assert all(match["job"]["title"].startswith(role) for match in data["matches"])
        assert ids[0] != ids[1]
        response = client.post("/api/v1/jobs/search", json={"resume_id": ids[1]})
        assert response.status_code == 200
        assert response.json()["queries"][0]["keywords"] == "HR Assistant"


def test_saved_resume_expands_search_after_model_failure(settings):
    from app.core.errors import AgentError
    from app.schemas.resume import Experience, Project, ResumeProfile

    class NoQueryModel(OpenRouter):
        async def structured(self, schema, instruction, data):
            raise AgentError("Model unavailable.", 503)

    profile = ResumeProfile(
        location="Karachi, Pakistan",
        experience=[Experience(title="Full-Stack Developer")],
        professional_summary="Seeking a junior role in AI engineering or Python backend development.",
        projects=[Project(technologies=["Python", "LangChain"])],
        skills=["Python", "RAG", "LangGraph"],
    )
    model = NoQueryModel(settings)
    app = create_app(settings, JobAgent(settings, llm=model, adapters=[IndeedAdapter()]))
    with TestClient(app) as client:
        import asyncio
        from app.schemas.job import SearchQuery
        current = asyncio.run(app.state.store.save_resume(
            profile, "resume.pdf", [SearchQuery(keywords="Full-Stack Developer")],
        ))
        response = client.post("/api/v1/jobs/search", json={"resume_id": str(current.resume_id)})
        assert response.status_code == 200, response.text
        data = response.json()
        assert [query["keywords"] for query in data["queries"]][:3] == [
            "AI engineering", "Python backend development", "Full-Stack Developer",
        ]
        assert any(query["keywords"] == "Python LangChain" for query in data["queries"])
        assert all(query["location"] == "Pakistan" for query in data["queries"])
        assert len(data["metrics"]["query_outcomes"]) == len(data["queries"])
