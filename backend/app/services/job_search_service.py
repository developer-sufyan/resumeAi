import asyncio
import logging
import re
from itertools import zip_longest

import httpx
from bs4 import BeautifulSoup

from app.core.config import Settings
from app.core.llm import OpenRouter
from app.schemas.job import Job, PlatformResult, QueryList, SearchQuery
from app.schemas.resume import ResumeProfile
from app.tools.job_platforms.base import BaseJobAdapter
from app.tools.job_platforms.company_careers import CareerPagesAdapter
from app.tools.job_platforms.public_job_boards import AshbyAdapter, LeverAdapter, WorkableAdapter
from app.tools.job_platforms.duckduckgo import DuckDuckGoAdapter
from app.tools.job_platforms.pakistan_feeds import RecruiteeAdapter, SmartRecruitersAdapter
from app.tools.job_platforms.njp import NJPAdapter
from app.tools.job_platforms.indeed import IndeedAdapter
from app.tools.job_platforms.linkedin import LinkedInAdapter
from app.services.discovery_validation import GENERIC, STOP, tokens
from app.utils.text_cleaner import normalized

logger = logging.getLogger(__name__)


class JobSearchService:
    def __init__(
        self, settings: Settings, llm: OpenRouter,
        adapters: list[BaseJobAdapter] | None = None,
    ) -> None:
        self.settings = settings
        self.llm = llm
        self.adapters = adapters if adapters is not None else self._default_adapters()

    def _default_adapters(self) -> list[BaseJobAdapter]:
        careers = CareerPagesAdapter(
            [board for board in self.settings.career_boards if re.fullmatch(r"[A-Za-z0-9_-]+", board)],
            self.settings.career_page_urls,
            timeout=self.settings.platform_timeout * 0.8,
        )
        sources: list[BaseJobAdapter] = [
            careers,
            LeverAdapter(self.settings.lever_boards, self.settings.platform_timeout * 0.8),
            AshbyAdapter(self.settings.ashby_boards, self.settings.platform_timeout * 0.8),
            WorkableAdapter(self.settings.workable_boards, self.settings.platform_timeout * 0.8),
            SmartRecruitersAdapter(self.settings.smartrecruiters_boards, self.settings.platform_timeout * 0.8),
            RecruiteeAdapter(self.settings.recruitee_boards, self.settings.platform_timeout * 0.8),
            IndeedAdapter(), LinkedInAdapter(),
        ]
        if self.settings.enable_duckduckgo:
            sources.append(DuckDuckGoAdapter())
        if self.settings.enable_njp:
            sources.append(NJPAdapter())
        return sources

    async def queries(self, profile: ResumeProfile) -> list[SearchQuery]:
        grounded = self.fallback_queries(profile)
        if not grounded:
            return []
        if profile._local_extraction:
            return grounded
        async with asyncio.timeout(self.settings.query_model_budget):
            result = await self._query_with_model(profile)

        evidence = tokens(" ".join([*self.profile_titles(profile), *self.profile_skills(profile),
                                   profile.professional_summary or "",
                                   *(project.description or "" for project in profile.projects),
                                   *(item for role in profile.experience for item in role.highlights)]))
        locations = list(dict.fromkeys(query.location for query in grounded))
        generated = [
            SearchQuery(keywords=query.keywords, location=location)
            for query in result.queries
            if (terms := tokens(query.keywords) - STOP - GENERIC) and terms & evidence
            for location in locations
        ]
        # Interleave local evidence and inferred phrases so neither can exhaust the budget.
        ordered = [
            query for pair in zip_longest(generated, grounded)
            for query in pair if query is not None
        ]
        if profile.preferences.job_titles or (profile.professional_summary and re.search(r"\b(?:seeking|aiming for|interested in)\b", profile.professional_summary, re.I)):
            ordered.insert(0, grounded[0])
        return self.unique_queries(ordered)

    async def _query_with_model(self, profile: ResumeProfile) -> QueryList:
        return await self.llm.structured(
            QueryList,
            f"Generate up to {self.settings.max_queries} short, distinct Pakistan job searches. "
            "Suggest related and emerging junior roles, skill combinations and responsibility phrases "
            "supported by the candidate's target roles, projects and experience. "
            "Use one role or one to two complementary skills per phrase. "
            "Do not include names, employers, contact details or other identifiers.",
            profile.model_dump_json(exclude={"full_name", "email", "phone"}),
        )

    def unique_queries(self, queries: list[SearchQuery], *, bounded: bool = True) -> list[SearchQuery]:
        unique: dict[tuple[str, str], SearchQuery] = {}
        for query in queries:
            key = normalized(query.keywords), normalized(query.location)
            unique.setdefault(key, query)
        result = list(unique.values())
        return result[:self.settings.max_queries] if bounded else result

    @staticmethod
    def profile_titles(profile: ResumeProfile) -> list[str]:
        titles = profile.preferences.job_titles or [
            experience.title for experience in profile.experience if experience.title
        ]
        return [title for title in titles if title.strip()]

    @staticmethod
    def profile_skills(profile: ResumeProfile) -> list[str]:
        return [*profile.skills, *profile.frameworks, *profile.programming_languages,
                *profile.tools_and_technologies,
                *(technology for project in profile.projects for technology in project.technologies)]

    def fallback_queries(self, profile: ResumeProfile) -> list[SearchQuery]:
        titles = self.profile_titles(profile)
        summary = profile.professional_summary or ""
        # Recover explicit targets embedded in prose by older resume parsers.
        target = re.search(r"\b(?:seeking|aiming for|interested in)\b[^.?!]*?\b(?:roles?|positions?) in ([^.?!]+)", summary, re.I)
        preferred = re.split(r",\s*|\s+(?:or|and)\s+", target[1]) if target else []
        terms = [*profile.preferences.job_titles, *preferred, *titles]
        project_skills = [[skill for skill in project.technologies if skill.strip()]
                          for project in profile.projects]
        terms.extend(group[0] for group in project_skills if group)
        terms.extend(" ".join(group[:2]) for group in project_skills if len(group) >= 2)
        terms.extend(self.profile_skills(profile))
        locations = profile.preferences.locations or ["Pakistan"]
        if profile.preferences.remote is True:
            locations = [f"{location} (remote)" for location in locations if "remote" not in location.casefold()] or locations
        return self.unique_queries([
            SearchQuery(keywords=term.strip()[:100], location=location.strip()[:80] or "Pakistan")
            for term in terms if term.strip() for location in locations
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
                adapter.search(queries, client),
                self.settings.platform_timeout,
            )
            return result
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
