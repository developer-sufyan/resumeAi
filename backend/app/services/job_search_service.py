import asyncio
import logging

import httpx
from bs4 import BeautifulSoup

from app.core.config import Settings
from app.core.llm import OpenRouter
from app.schemas.job import Job, PlatformResult, QueryList, SearchQuery
from app.schemas.resume import ResumeProfile
from app.tools.job_platforms.base import BaseJobAdapter
from app.tools.job_platforms.indeed import IndeedAdapter
from app.tools.job_platforms.linkedin import LinkedInAdapter
from app.tools.job_platforms.mustakbil import MustakbilAdapter
from app.tools.job_platforms.njp import NJPAdapter
from app.tools.job_platforms.rozee import RozeeAdapter
from app.utils.text_cleaner import normalized

logger = logging.getLogger(__name__)


class JobSearchService:
    def __init__(
        self, settings: Settings, llm: OpenRouter,
        adapters: list[BaseJobAdapter] | None = None,
    ) -> None:
        self.settings = settings
        self.llm = llm
        self.adapters = adapters if adapters is not None else [
            RozeeAdapter(), MustakbilAdapter(), IndeedAdapter(), LinkedInAdapter(), NJPAdapter()
        ]

    async def queries(self, profile: ResumeProfile) -> list[SearchQuery]:
        result = await self.llm.structured(
            QueryList,
            f"Generate up to {self.settings.max_queries} distinct short job searches "
            "focused on Pakistan. Use job titles and core skills as keywords. Use Pakistan "
            "when the candidate has no specific location preference. Never include personal "
            "names, contact information, employer names, or other personal identifiers.",
            profile.model_dump_json(exclude={"full_name", "email", "phone"}),
        )
        return self.unique_queries(result.queries)

    def unique_queries(self, queries: list[SearchQuery]) -> list[SearchQuery]:
        unique: dict[tuple[str, str], SearchQuery] = {}
        for query in queries:
            key = normalized(query.keywords), normalized(query.location)
            unique.setdefault(key, query)
        return list(unique.values())[:self.settings.max_queries]

    def fallback_queries(self, profile: ResumeProfile) -> list[SearchQuery]:
        terms = [
            *profile.preferences.job_titles,
            *(experience.title for experience in profile.experience if experience.title),
            *profile.skills, *profile.frameworks, *profile.programming_languages,
        ]
        location = (next(iter(profile.preferences.locations), None) or profile.location or "Pakistan").strip()
        return self.unique_queries([
            SearchQuery(keywords=term.strip()[:100], location=location[:80] or "Pakistan")
            for term in terms if term.strip()
        ])

    async def search(self, queries: list[SearchQuery]) -> list[PlatformResult]:
        """Isolate timeouts and failures while running platform searches concurrently."""
        async with httpx.AsyncClient(timeout=self.settings.platform_timeout) as client:
            return await asyncio.gather(*[
                self._search_one(adapter, queries, client) for adapter in self.adapters
            ])

    async def _search_one(
        self, adapter: BaseJobAdapter, queries: list[SearchQuery], client: httpx.AsyncClient,
    ) -> PlatformResult:
        try:
            result = await asyncio.wait_for(
                adapter.search(queries, client, self.settings.max_jobs_per_platform),
                self.settings.platform_timeout,
            )
            return result.model_copy(update={"jobs": result.jobs[:self.settings.max_jobs_per_platform]})
        except Exception as exc:
            logger.warning("platform_search_failed", extra={"event_fields": {
                "platform": adapter.name, "error_type": type(exc).__name__,
            }})
            message = "Platform timed out." if isinstance(exc, (TimeoutError, httpx.TimeoutException)) else "Platform search failed."
            return PlatformResult(platform=adapter.name, status="error", message=message)

    @staticmethod
    def normalize(jobs: list[Job]) -> list[Job]:
        """Clean supplied or authorized listing data without fetching the listing URLs."""
        output = []
        for job in jobs:
            description = job.description
            if "<" in description:
                soup = BeautifulSoup(description, "html.parser")
                for element in soup(["script", "style"]):
                    element.decompose()
                description = soup.get_text(" ", strip=True)
            output.append(job.model_copy(update={"description": " ".join(description.split())}))
        return output
