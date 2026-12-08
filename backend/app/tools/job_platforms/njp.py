from app.schemas.job import SearchQuery
from app.tools.job_platforms.base import ManualJobAdapter


class NJPAdapter(ManualJobAdapter):
    name = "National Jobs Portal"
    reason = "Use the official vacancy search. Automated listing access has not been verified."

    def link(self, query: SearchQuery) -> str:
        return "https://www.njp.gov.pk/"
