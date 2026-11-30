import asyncio
from urllib.parse import parse_qs, urlsplit

import httpx

from app.core.config import Settings
from app.core.llm import OpenRouter
from app.schemas.job import PlatformResult, SearchQuery
from app.services.job_search_service import JobSearchService
from app.tools.job_platforms.base import BaseJobAdapter


def test_five_manual_adapters_preserve_queries(settings: Settings) -> None:
    service = JobSearchService(settings, OpenRouter(settings))
    query = SearchQuery(keywords="C++ & Python", location="Lahore")
    results = asyncio.run(service.search([query]))
    assert [result.platform for result in results] == [
        "Rozee.pk", "Mustakbil.com", "Indeed Pakistan", "LinkedIn Jobs", "National Jobs Portal",
    ]
    for result in results:
        assert result.status == "manual"
        assert result.jobs == []
        assert result.links[0].query == query
    assert parse_qs(urlsplit(str(results[2].links[0].url)).query)["q"] == [query.keywords]
    assert parse_qs(urlsplit(str(results[3].links[0].url)).query)["keywords"] == [query.keywords]
    assert str(results[0].links[0].url) == "https://www.rozee.pk/EN/job/jsearch/q/C%2B%2B%20%26%20Python"
    assert str(results[1].links[0].url) == "https://www.mustakbil.com/jobs/pakistan/lahore"
    assert str(results[4].links[0].url) == "https://www.njp.gov.pk/"


def test_search_is_concurrent_and_failure_isolated(settings: Settings) -> None:
    async def check() -> None:
        started = asyncio.Event()

        class Healthy(BaseJobAdapter):
            name = "healthy"

            async def search(self, queries: list[SearchQuery], client: httpx.AsyncClient, limit: int) -> PlatformResult:
                started.set()
                return PlatformResult(platform=self.name, status="live")

        class Unavailable(BaseJobAdapter):
            name = "unavailable"

            async def search(self, queries: list[SearchQuery], client: httpx.AsyncClient, limit: int) -> PlatformResult:
                await started.wait()
                raise RuntimeError("upstream error")

        class Slow(BaseJobAdapter):
            name = "slow"

            async def search(self, queries: list[SearchQuery], client: httpx.AsyncClient, limit: int) -> PlatformResult:
                await asyncio.sleep(10)
                raise AssertionError("timeout failed")

        service = JobSearchService(settings.model_copy(update={"platform_timeout": 0.2}),
                                   OpenRouter(settings), [Unavailable(), Healthy(), Slow()])
        results = await service.search([SearchQuery(keywords="Python")])
        assert [result.status for result in results] == ["error", "live", "error"]
        assert results[0].message == "Platform search failed."
        assert results[2].message == "Platform timed out."

    asyncio.run(check())
