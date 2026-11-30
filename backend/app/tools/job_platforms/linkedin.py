from app.schemas.job import SearchQuery
from app.tools.job_platforms.base import ManualJobAdapter
from app.utils.helpers import search_url


class LinkedInAdapter(ManualJobAdapter):
    name = "LinkedIn Jobs"
    reason = "Automated access requires written authorization."

    def link(self, query: SearchQuery) -> str:
        return search_url("https://www.linkedin.com/jobs/search/", keywords=query.keywords, location=query.location)
