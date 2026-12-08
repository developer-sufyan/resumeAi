from asyncio import to_thread

from app.agents.state import AgentState
from app.core.config import Settings
from app.core.errors import AgentError
from app.schemas.job import SearchQuery
from app.schemas.matching import QueryOutcome, SearchMetrics, SearchReport
from app.services.deduplication_service import deduplicate
from app.services.discovery_validation import relevant, validate_discovered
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
            profile = await self.resumes.parse(state["text"])
            if profile._local_extraction:
                return {"profile": profile, "warnings": [
                    "OpenRouter timed out. Search used job titles and skills extracted locally from the PDF."
                ]}
            return {"profile": profile}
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
            return {"queries": self.jobs.unique_queries(explicit, bounded=False)}
        try:
            queries = await self.jobs.queries(state["profile"])
        except AgentError as exc:
            return {"queries": [], "warnings": [*state.get("warnings", []), str(exc)]}
        except TimeoutError:
            return {"queries": [], "warnings": [
                *state.get("warnings", []), "OpenRouter query generation timed out."
            ]}
        return {"queries": self.prioritize_queries(state, queries)}

    def fallback_queries(self, state: AgentState) -> AgentState:
        queries = self.jobs.fallback_queries(state["profile"])
        if not queries and not state.get("supplied_jobs"):
            return {"error": AgentError("Supply job titles, skills or explicit search queries.")}
        return {"queries": self.prioritize_queries(state, queries), "warnings": [
            *state.get("warnings", []),
            "Search phrases were derived locally from the resume.",
        ]}

    def prioritize_queries(self, state: AgentState, queries: list[SearchQuery]) -> list[SearchQuery]:
        proven = [query for query in state.get("prior_queries", []) if query in queries]
        return self.jobs.unique_queries([*proven, *queries])

    async def search_platforms(self, state: AgentState) -> AgentState:
        queries = state["queries"]
        return {"platforms": await self.jobs.search(queries) if queries else []}

    def normalize_jobs(self, state: AgentState) -> AgentState:
        listings = [job for platform in state["platforms"] for job in platform.jobs]
        return {"jobs": self.jobs.normalize([*listings, *state.get("supplied_jobs", [])])}

    def validate_jobs(self, state: AgentState) -> AgentState:
        jobs = []
        for job in state["jobs"]:
            if job.source in {"live", "cached"} and job.platform in {"Greenhouse", "Employer careers", "Lever", "Ashby", "Workable", "SmartRecruiters", "Recruitee"}:
                verified = validate_discovered(job)
                if verified:
                    jobs.append(verified)
            else:
                jobs.append(job)
        return {"jobs": jobs}

    def remove_duplicates(self, state: AgentState) -> AgentState:
        unique = deduplicate(state["jobs"])
        return {"jobs": unique, "duplicate_count": len(state["jobs"]) - len(unique)}

    def score_jobs(self, state: AgentState) -> AgentState:
        profile = state["profile"]
        preferences = profile.preferences
        def allowed(job):
            if preferences.remote is not None and job.remote is not preferences.remote:
                return False
            if preferences.employment_types and not any(
                mode.casefold().replace("-", " ") == (job.employment_type or "").casefold().replace("-", " ")
                for mode in preferences.employment_types
            ):
                return False
            return True

        return {"matches": [
            match_job(profile, job, self.settings.match_weights) for job in state["jobs"] if allowed(job)
        ]}

    def rank_jobs(self, state: AgentState) -> AgentState:
        return {"matches": rank(state["matches"])}

    def report(self, state: AgentState) -> AgentState:
        relevant_matches = [match for match in state["matches"] if match.score >= 50]
        unique = len(state["jobs"])
        duplicates = state.get("duplicate_count", 0)
        return {"report": SearchReport(
            queries=state["queries"], platforms=[
                platform.model_copy(update={"jobs": []}) for platform in state["platforms"]
            ],
            metrics=SearchMetrics(
                discovered=unique + duplicates, unique=unique, relevant=len(relevant_matches),
                duplicates_removed=duplicates,
                query_outcomes=[
                    QueryOutcome(query=query, relevant_matches=sum(
                        relevant(match.job, [query]) for match in relevant_matches
                        if match.job.source in {"live", "cached"}
                    )) for query in state["queries"]
                ],
            ),
            matches=state["matches"], warnings=state.get("warnings", []),
        )}
