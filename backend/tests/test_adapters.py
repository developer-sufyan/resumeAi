import asyncio
from urllib.parse import parse_qs, urlsplit

import httpx

from app.core.config import Settings
from app.core.llm import OpenRouter
from app.schemas.job import PlatformResult, SearchQuery
from app.services.job_search_service import JobSearchService
from app.tools.job_platforms.base import BaseJobAdapter


def test_default_provider_registry_and_manual_fallbacks(settings: Settings, monkeypatch) -> None:
    async def instant_answer(client, request, **kwargs):
        assert request.url.host == "api.duckduckgo.com"
        return httpx.Response(200, json={"Results": [], "RelatedTopics": []})

    monkeypatch.setattr(httpx.AsyncClient, "send", instant_answer)
    settings = settings.model_copy(update={"career_boards": [], "lever_boards": [], "ashby_boards": [], "workable_boards": [], "smartrecruiters_boards": [], "recruitee_boards": []})
    service = JobSearchService(settings, OpenRouter(settings))
    query = SearchQuery(keywords="Junior C++ & Python Developer", location="Lahore, Pakistan")
    results = asyncio.run(service.search([query]))
    assert [result.platform for result in results] == ["Employer careers", "Lever", "Ashby", "Workable", "SmartRecruiters", "Recruitee", "Indeed Pakistan", "LinkedIn Jobs", "DuckDuckGo"]
    results = results[-3:]
    for result in results:
        assert result.status == "manual"
        assert not result.jobs
        assert result.links[0].query == query
    indeed = urlsplit(str(results[0].links[0].url))
    linkedin = urlsplit(str(results[1].links[0].url))
    assert (indeed.hostname, indeed.path) == ("pk.indeed.com", "/jobs")
    assert (linkedin.hostname, linkedin.path) == ("www.linkedin.com", "/jobs/search/")
    assert parse_qs(indeed.query) == {"q": [query.keywords], "l": [query.location]}
    assert parse_qs(linkedin.query) == {"keywords": [query.keywords], "location": [query.location]}


def test_search_is_concurrent_and_failure_isolated(settings: Settings) -> None:
    async def check() -> None:
        started = asyncio.Event()

        class Healthy(BaseJobAdapter):
            name = "healthy"

            async def search(self, queries: list[SearchQuery], client: httpx.AsyncClient) -> PlatformResult:
                started.set()
                return PlatformResult(platform=self.name, status="live")

        class Unavailable(BaseJobAdapter):
            name = "unavailable"

            async def search(self, queries: list[SearchQuery], client: httpx.AsyncClient) -> PlatformResult:
                await started.wait()
                raise RuntimeError("upstream error")

        class Slow(BaseJobAdapter):
            name = "slow"

            async def search(self, queries: list[SearchQuery], client: httpx.AsyncClient) -> PlatformResult:
                await asyncio.sleep(10)
                raise AssertionError("timeout failed")

        service = JobSearchService(settings.model_copy(update={"platform_timeout": 0.2}),
                                   OpenRouter(settings), [Unavailable(), Healthy(), Slow()])
        results = await service.search([SearchQuery(keywords="Python")])
        assert [result.status for result in results] == ["error", "live", "error"]
        assert results[0].message == "Platform search failed."
        assert results[2].message == "Platform timed out."

    asyncio.run(check())



def test_duckduckgo_instant_answers_are_not_listings():
    import asyncio
    import httpx

    from app.schemas.job import SearchQuery
    from app.tools.job_platforms.duckduckgo import DuckDuckGoAdapter

    async def check():
        def respond(request):
            assert request.url.host == "api.duckduckgo.com"
            assert request.url.params["q"] == "Python Karachi, Pakistan jobs"
            assert request.url.params["format"] == "json"
            return httpx.Response(200, json={"RelatedTopics": [{"FirstURL": "https://example.com/topic"}]})

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            result = await DuckDuckGoAdapter().search(
                [SearchQuery(keywords="Python", location="Karachi, Pakistan")], client,
            )
        assert result.status == "manual"
        assert not result.jobs
        assert result.links[0].url.host == "duckduckgo.com"

    asyncio.run(check())
