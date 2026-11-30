from app.schemas.job import SearchQuery
from app.tools.job_platforms.base import ManualJobAdapter


class NJPAdapter(ManualJobAdapter):
    name = "National Jobs Portal"
    reason = "Enter your keywords and location using the portal's vacancy search."

    def link(self, query: SearchQuery) -> str:
        return "https://www.njp.gov.pk/"
