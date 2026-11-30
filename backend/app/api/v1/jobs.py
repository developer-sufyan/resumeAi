from fastapi import APIRouter

from app.api.dependencies import Agent, Store
from app.core.errors import AgentError
from app.schemas.api import SearchRequest
from app.schemas.matching import SearchReport

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/search", responses={404: {}})
async def search(request: SearchRequest, agent: Agent, store: Store) -> SearchReport:
    """Search using a submitted profile or an existing resume ID."""
    profile = request.profile if request.profile is not None else store.get_resume(request.resume_id)
    report = await agent.search(profile, request.queries, request.jobs)
    store.latest = report
    return report


@router.get("/results", responses={404: {}})
async def results(store: Store) -> SearchReport:
    """Return the latest completed search for this application process."""
    if store.latest is None:
        raise AgentError("No search has completed yet.", 404)
    return store.latest
