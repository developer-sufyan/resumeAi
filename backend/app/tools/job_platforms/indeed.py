from app.schemas.job import SearchQuery
from app.tools.job_platforms.base import ManualJobAdapter
from app.utils.helpers import search_url


class IndeedAdapter(ManualJobAdapter):
    name = "Indeed Pakistan"
    reason = "Automated integration requires Indeed approval."

    def link(self, query: SearchQuery) -> str:
        return search_url("https://pk.indeed.com/jobs", q=query.keywords, l=query.location)
