import asyncio
import json
from urllib.parse import urlencode

from app.schemas.job import PlatformResult, SearchLink
from app.tools.job_platforms.base import BaseJobAdapter
from app.tools.job_platforms.company_careers import bounded_get


class DuckDuckGoAdapter(BaseJobAdapter):
    name = "DuckDuckGo"

    async def search(self, queries, client):
        async def lookup(query):
            phrase = f"{query.keywords} {query.location} jobs"
            payload = json.loads(await bounded_get(
                client, "https://api.duckduckgo.com/", params={"q": phrase, "format": "json"},
            ))
            if not isinstance(payload, dict):
                raise ValueError("Invalid DuckDuckGo Instant Answer response")

        selected = queries[:3]
        outcomes = await asyncio.gather(*(lookup(query) for query in selected), return_exceptions=True)
        message = "DuckDuckGo Instant Answers do not provide job listings."
        if any(isinstance(outcome, Exception) for outcome in outcomes):
            message += " Some Instant Answer requests were unavailable."
        return PlatformResult(
            platform=self.name, status="manual", message=message,
            links=[
                SearchLink(query=query, url="https://duckduckgo.com/?" + urlencode({
                    "q": f"{query.keywords} {query.location} jobs",
                }))
                for query in selected
            ],
        )
