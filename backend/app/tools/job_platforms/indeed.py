from app.schemas.job import SearchQuery
from app.tools.job_platforms.base import ManualJobAdapter
from app.utils.helpers import search_url


class IndeedAdapter(ManualJobAdapter):
    name = "Indeed Pakistan"
    reason = "Indeed search link. A listing feed requires an approved integration."

    def link(self, query: SearchQuery) -> str:
        return search_url("https://pk.indeed.com/jobs", q=query.keywords, l=query.location)
