from urllib.parse import quote

from app.schemas.job import SearchQuery
from app.tools.job_platforms.base import ManualJobAdapter


class RozeeAdapter(ManualJobAdapter):
    name = "Rozee.pk"
    reason = "Opens the keyword search on Rozee. Select your city using Rozee's City filter."

    def link(self, query: SearchQuery) -> str:
        return f"https://www.rozee.pk/EN/job/jsearch/q/{quote(query.keywords, safe='')}"
