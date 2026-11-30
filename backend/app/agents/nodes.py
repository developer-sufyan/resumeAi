from asyncio import to_thread

from app.agents.state import AgentState
from app.core.config import Settings
from app.core.errors import AgentError
from app.schemas.matching import SearchReport
from app.services.deduplication_service import deduplicate
from app.services.job_search_service import JobSearchService
from app.services.matching_service import match_job
from app.services.ranking_service import rank
from app.services.resume_service import ResumeService
from app.tools.resume.pdf_extractor import extract_text, validate_pdf


class Nodes:
    def __init__(self, settings: Settings, resumes: ResumeService, jobs: JobSearchService) -> None:
        self.settings = settings
        self.resumes = resumes
        self.jobs = jobs

    def load_resume(self, state: AgentState) -> AgentState:
        try:
            validate_pdf(state["pdf"], self.settings)
        except AgentError as exc:
            return {"error": exc}
        return {}

    async def extract_resume(self, state: AgentState) -> AgentState:
        try:
            return {"text": await to_thread(extract_text, state["pdf"], self.settings)}
        except AgentError as exc:
            return {"error": exc}

    async def parse_resume(self, state: AgentState) -> AgentState:
        try:
            return {"profile": await self.resumes.parse(state["text"])}
        except AgentError as exc:
            return {"error": exc}

    def validate_resume(self, state: AgentState) -> AgentState:
        try:
            self.resumes.validate(state["profile"])
        except AgentError as exc:
            return {"error": exc}
        return {}

    async def generate_queries(self, state: AgentState) -> AgentState:
        explicit = state.get("queries")
        if explicit:
            return {"queries": self.jobs.unique_queries(explicit)}
        try:
            queries = await self.jobs.queries(state["profile"])
        except AgentError as exc:
            if state.get("require_ai"):
                return {"error": exc}
            return {"queries": [], "warnings": [str(exc)]}
        return {"queries": queries}

    def fallback_queries(self, state: AgentState) -> AgentState:
        queries = self.jobs.fallback_queries(state["profile"])
        if not queries and not state.get("supplied_jobs"):
            return {"error": AgentError("Supply job titles, skills or explicit search queries.")}
        return {"queries": queries, "warnings": [
            *state.get("warnings", []),
            "Using candidate titles and skills for search when available.",
        ]}

    async def search_platforms(self, state: AgentState) -> AgentState:
        queries = state["queries"]
        return {"platforms": await self.jobs.search(queries) if queries else []}

    def normalize_jobs(self, state: AgentState) -> AgentState:
        listings = [job for platform in state["platforms"] for job in platform.jobs]
        return {"jobs": self.jobs.normalize([*listings, *state.get("supplied_jobs", [])])}

    def remove_duplicates(self, state: AgentState) -> AgentState:
        return {"jobs": deduplicate(state["jobs"])}

    def score_jobs(self, state: AgentState) -> AgentState:
        return {"matches": [
            match_job(state["profile"], job, self.settings.match_weights) for job in state["jobs"]
        ]}

    def rank_jobs(self, state: AgentState) -> AgentState:
        return {"matches": rank(state["matches"])}

    def report(self, state: AgentState) -> AgentState:
        return {"report": SearchReport(
            queries=state["queries"], platforms=[
                platform.model_copy(update={"jobs": []}) for platform in state["platforms"]
            ],
            matches=state["matches"], warnings=state.get("warnings", []),
        )}
