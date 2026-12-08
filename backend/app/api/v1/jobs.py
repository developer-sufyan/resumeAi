from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import Agent, Store
from app.core.errors import AgentError
from app.schemas.api import SearchRequest
from app.schemas.matching import SearchReport

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/search", responses={404: {}})
async def search(request: SearchRequest, agent: Agent, store: Store) -> SearchReport:
    """Search using a submitted profile or an existing resume ID."""
    previous_queries = []
    if request.resume_id is not None:
        saved = await store.get_resume(request.resume_id)
        profile = saved.profile
        queries = request.queries
        if not queries:
            previous = await store.latest_search(request.resume_id)
            if previous and previous.metrics:
                active = {(q.keywords.casefold(), q.location.casefold()) for q in saved.active_queries}
                if active == {(q.keywords.casefold(), q.location.casefold()) for q in previous.queries}:
                    previous_queries = [
                        item.query for item in sorted(previous.metrics.query_outcomes,
                                                     key=lambda item: -item.relevant_matches)
                        if item.relevant_matches
                    ][:3]
    else:
        profile = request.profile
        queries = request.queries
    report = await agent.search(profile, queries, request.jobs, prior_queries=previous_queries)
    await store.save_search(report, request.resume_id)
    return report


@router.get("/results", responses={404: {}})
async def results(store: Store, resume_id: UUID | None = None) -> SearchReport:
    """Return the latest completed search, optionally scoped to a resume."""
    report = await store.latest_search(resume_id)
    if report is None:
        raise AgentError("No search has completed yet.", 404)
    return report
