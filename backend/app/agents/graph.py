from langgraph.graph import END, START, StateGraph

from app.agents.nodes import Nodes
from app.agents.state import AgentState, has_error
from app.agents.subgraphs.job_search_graph import build_job_search_graph
from app.agents.subgraphs.matching_graph import build_matching_graph
from app.agents.subgraphs.resume_graph import build_resume_graph
from app.core.config import Settings
from app.core.llm import OpenRouter
from app.schemas.job import Job, SearchQuery
from app.schemas.matching import AgentReport, SearchReport
from app.schemas.resume import ResumeProfile
from app.services.job_search_service import JobSearchService
from app.services.resume_service import ResumeService
from app.tools.job_platforms.base import BaseJobAdapter


def entry(state: AgentState) -> str:
    return "resume" if "pdf" in state else "search"


def checked(state: AgentState) -> AgentState:
    if "error" in state:
        raise state["error"]
    return state


class JobAgent:
    def __init__(
        self, settings: Settings, llm: OpenRouter | None = None,
        adapters: list[BaseJobAdapter] | None = None,
    ) -> None:
        llm = llm or OpenRouter(settings)
        self.jobs = JobSearchService(settings, llm, adapters)
        nodes = Nodes(settings, ResumeService(llm), self.jobs)
        self.resume_graph = build_resume_graph(nodes)
        graph = StateGraph(AgentState)
        graph.add_node("resume", self.resume_graph)
        graph.add_node("search", build_job_search_graph(nodes))
        graph.add_node("matching", build_matching_graph(nodes))
        graph.add_node("report", nodes.report)
        graph.add_conditional_edges(START, entry, {"resume": "resume", "search": "search"})
        graph.add_conditional_edges("resume", has_error, {True: END, False: "search"})
        graph.add_conditional_edges("search", has_error, {True: END, False: "matching"})
        graph.add_edge("matching", "report")
        graph.add_edge("report", END)
        self.graph = graph.compile()

    def resume_keywords(self, profile: ResumeProfile) -> list[SearchQuery]:
        return self.jobs.fallback_queries(profile)

    async def analyze(self, pdf: bytes) -> ResumeProfile:
        state = checked(await self.resume_graph.ainvoke({"pdf": pdf}))
        return state["profile"]

    async def search(
        self, profile: ResumeProfile, queries: list[SearchQuery] | None = None,
        jobs: list[Job] | None = None,
        *, prior_queries: list[SearchQuery] | None = None,
    ) -> SearchReport:
        state = checked(await self.graph.ainvoke({
            "profile": profile, "queries": queries or [], "supplied_jobs": jobs or [],
            "prior_queries": prior_queries or [],
        }))
        return state["report"]

    async def run(
        self, pdf: bytes, jobs: list[Job] | None = None,
    ) -> AgentReport:
        state = checked(await self.graph.ainvoke({
            "pdf": pdf, "supplied_jobs": jobs or [],
        }))
        return AgentReport(profile=state["profile"], **state["report"].model_dump())
