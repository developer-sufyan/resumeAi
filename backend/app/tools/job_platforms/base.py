from abc import ABC, abstractmethod

import httpx

from app.schemas.job import PlatformResult, SearchLink, SearchQuery


class BaseJobAdapter(ABC):
    """Return standardized jobs and platform-specific search status."""

    name: str

    @abstractmethod
    async def search(
        self, queries: list[SearchQuery], client: httpx.AsyncClient, limit: int
    ) -> PlatformResult:
        """Retrieve up to limit authorized listings or return manual search links."""


class ManualJobAdapter(BaseJobAdapter):
    reason: str

    @abstractmethod
    def link(self, query: SearchQuery) -> str:
        """Return a human-facing search page."""

    async def search(
        self, queries: list[SearchQuery], client: httpx.AsyncClient, limit: int
    ) -> PlatformResult:
        return PlatformResult(
            platform=self.name, status="manual", message=self.reason,
            links=[SearchLink(query=query, url=self.link(query)) for query in queries],
        )
