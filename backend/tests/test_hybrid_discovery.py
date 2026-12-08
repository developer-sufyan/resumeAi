import asyncio
import json

import pymupdf
from fastapi.testclient import TestClient
import os

import httpx
import pytest

from app.agents.graph import JobAgent
from app.core.llm import OpenRouter
from app.main import create_app
from app.schemas.job import QueryList, SearchQuery
from app.schemas.resume import ResumeProfile
from app.services.deduplication_service import deduplicate
from app.services.discovery_validation import validate_discovered, public_url
from app.tools.job_platforms.company_careers import CareerPagesAdapter, greenhouse_job
from app.tools.job_platforms.njp import NJPAdapter
from app.tools.job_platforms.public_job_boards import AshbyAdapter, LeverAdapter, WorkableAdapter

QUERY = SearchQuery(keywords="Sales Development Representative", location="Lahore")
JOB_URL = "https://job-boards.greenhouse.io/podium81/jobs/123"
ROW = {"id": 123, "title": "Associate Sales Development Representative", "company_name": "Podium",
       "location": {"name": "Lahore, Pakistan"}, "absolute_url": JOB_URL, "content": "<p>Customer support</p>"}


def test_employer_partial_failure_and_expiration():
    async def check():
        def respond(request):
            if "/blocked/" in request.url.path:
                return httpx.Response(403)
            return httpx.Response(200, json={"jobs": [ROW,
                {**ROW, "id": 124, "application_deadline": "2000-01-01"},
                {**ROW, "id": 125, "location": {"name": "London, United Kingdom"}},
            ]})

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            result = await CareerPagesAdapter(["podium81", "blocked"], []).search([QUERY], client)
        assert result.status == "live" and "1 employer source" in result.message
        job, = result.jobs
        assert len(deduplicate([job, greenhouse_job(ROW)])) == 1
        assert not public_url("https://localhost/private")
    asyncio.run(check())


def test_json_ld_obeys_robots_and_checks_the_application_link():
    async def check():
        calls = []
        page = "https://employer.example/jobs/junior-engineer"

        def respond(request):
            calls.append(request.url.path)
            if request.url.path == "/robots.txt":
                return httpx.Response(200, text="User-agent: *\nDisallow: /jobs/blocked\n")
            return httpx.Response(200, text="""<script type="application/ld+json">{
                "@type":"JobPosting","title":"Junior Software Engineer",
                "hiringOrganization":{"name":"Employer"},"jobLocation":{"address":{
                    "addressLocality":"Karachi","addressCountry":"PK"}},
                "potentialAction":{"@type":"ApplyAction","target":"https://employer.example/apply/123"}
            }</script>""")

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            adapter = CareerPagesAdapter([], [page, "https://employer.example/jobs/blocked"])
            result = await adapter.search([SearchQuery(keywords="Software Engineer", location="Karachi")], client)
            manual = await NJPAdapter().search([QUERY], client)
        assert calls == ["/robots.txt", "/jobs/junior-engineer"]
        assert manual.status == "manual" and not manual.jobs
        job, = result.jobs
        assert str(job.application_url) == "https://employer.example/apply/123"
        assert validate_discovered(job).application_type == "direct"
    asyncio.run(check())


@pytest.mark.skipif(os.getenv("RUN_LIVE_DISCOVERY") != "1", reason="Opt-in public feed check")
def test_real_public_pakistan_employer_jobs():
    async def check():
        async with httpx.AsyncClient(timeout=12, follow_redirects=False) as client:
            adapter = CareerPagesAdapter(["podium81", "joblogic"], [], timeout=10)
            result = await adapter.search([QUERY], client)
            assert result.status == "live" and result.jobs, result.message
            for job in result.jobs:
                assert job.location.endswith("Pakistan")
                verified = validate_discovered(job)
                assert verified and verified.application_url
                detail = await client.get(
                    f"https://boards-api.greenhouse.io/v1/boards/podium81/jobs/{job.source_job_id}")
                detail.raise_for_status()
                assert detail.json()["absolute_url"] == str(job.application_url)
                print(job.title, job.location, job.application_url)
    asyncio.run(check())


@pytest.mark.skipif(os.getenv("RUN_LIVE_DISCOVERY") != "1", reason="Opt-in public feed check")
@pytest.mark.parametrize("adapter_type, boards", [
    (LeverAdapter, ["circadiahealth", "USMobile"]),
    (AshbyAdapter, ["AdalFi", "tajir", "kodifly"]),
    (WorkableAdapter, ["pakistan-single-window"]),
])
def test_public_board_returns_live_pakistan_postings(adapter_type, boards):
    async def check():
        async with httpx.AsyncClient(timeout=12) as client:
            adapter = adapter_type(boards, timeout=10)
            result = await adapter.search([SearchQuery(keywords="entry level", location="Pakistan")], client)
            assert result.status == "live", result.message
            assert result.jobs, result.message
            for job in result.jobs:
                verified = validate_discovered(job)
                assert verified and verified.location.endswith("Pakistan") and verified.is_active
                assert verified.application_url or verified.job_url
            print(adapter.name, len(result.jobs), [(job.title, job.location, str(job.application_url or job.job_url)) for job in result.jobs])
    asyncio.run(check())


@pytest.mark.skipif(os.getenv("RUN_LIVE_DISCOVERY") != "1", reason="Opt-in public feed check")
def test_two_resume_niches_return_distinct_live_jobs_even_on_replacement(settings):
    class FixtureModel(OpenRouter):
        async def structured(self, schema, instruction, data):
            if schema is ResumeProfile:
                title, city = data.strip().splitlines()
                return ResumeProfile(location=city, preferences={"job_titles": [title], "locations": [city]})
            profile = json.loads(data)
            return QueryList(queries=[
                SearchQuery(keywords="Data Scientist", location="Pakistan"),
                SearchQuery(keywords=profile["preferences"]["job_titles"][0], location=profile["location"]),
            ])

    def pdf(title, city):
        with pymupdf.open() as doc:
            doc.new_page().insert_text((72, 72), f"{title}\n{city}")
            return doc.tobytes()

    settings = settings.model_copy(update={"platform_timeout": 20})
    app = create_app(settings, JobAgent(settings, llm=FixtureModel(settings)))
    with TestClient(app) as client:
        identifier = None
        seen = set()
        for title, city in [("Sales Development Representative", "Lahore"), ("HR Intern", "Karachi")]:
            response = client.post("/api/v1/agent/run", data={"resume_id": identifier} if identifier else {},
                                   files={"file": ("resume.pdf", pdf(title, city), "application/pdf")})
            assert response.status_code == 200, response.text
            report = response.json()
            if identifier:
                assert report["resume_id"] == identifier
            identifier = report["resume_id"]
            assert report["queries"] == [{"keywords": title, "location": city}]
            jobs = [match["job"] for match in report["matches"]]
            assert jobs, report["platforms"]
            assert all(job["location"] == f"{city}, Pakistan" for job in jobs)
            urls = {job["url"] for job in jobs}
            assert not urls & seen
            seen.update(urls)
            print(title, city, [(job["title"], job["url"]) for job in jobs])
        repeat = client.post("/api/v1/jobs/search", json={"resume_id": identifier})
        assert repeat.status_code == 200, repeat.text
        assert repeat.json()["queries"] == [{"keywords": "HR Intern", "location": "Karachi"}]
        assert all(match["job"]["location"] == "Karachi, Pakistan" for match in repeat.json()["matches"])
