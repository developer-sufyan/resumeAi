import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.agents.graph import JobAgent
from app.core.config import Settings
from app.core.llm import OpenRouter
from app.main import create_app

POSTING = {
    "title": "Backend Engineer", "url": "https://example.com/job", "company": "Example",
    "location": "Lahore", "required_skills": ["Python"],
}


def test_health_docs_and_missing_results(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").json() == {"status": "ok", "llm_configured": False}
        assert client.get("/docs").status_code == 200
        assert set(client.get("/openapi.json").json()["paths"]) == {
            "/api/v1/health", "/api/v1/resume/analyze", "/api/v1/jobs/search",
            "/api/v1/agent/run", "/api/v1/jobs/results",
        }
        assert client.get("/api/v1/jobs/results").status_code == 404


def test_analyze_search_and_complete_agent(
    settings: Settings, llm: OpenRouter, sample_path: Path,
) -> None:
    with TestClient(create_app(settings, JobAgent(settings, llm=llm))) as client:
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
        assert len(complete.json()["platforms"]) == 5
        assert "profile" not in client.get("/api/v1/jobs/results").json()


def test_validation_and_offline_search(settings: Settings, sample_path: Path) -> None:
    with TestClient(create_app(settings)) as client:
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
