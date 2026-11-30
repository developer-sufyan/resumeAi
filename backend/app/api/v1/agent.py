from typing import Annotated

from fastapi import APIRouter, Form, UploadFile
from pydantic import Field, TypeAdapter, ValidationError

from app.api.dependencies import Agent, Config, Store, read_pdf
from app.core.errors import AgentError
from app.schemas.job import PostingInput
from app.schemas.matching import AgentReport, SearchReport

router = APIRouter(prefix="/agent", tags=["agent"])
postings = TypeAdapter(Annotated[list[PostingInput], Field(max_length=100)])


@router.post("/run", responses={413: {}, 415: {}, 502: {}, 503: {}})
async def run(
    file: UploadFile, agent: Agent, store: Store, settings: Config,
    jobs: Annotated[str | None, Form(description="Optional JSON array of manually collected job postings")] = None,
) -> AgentReport:
    """Run PDF analysis, query generation, platform search and ranking."""
    pdf = await read_pdf(file, settings)
    try:
        listings = postings.validate_json(jobs) if jobs is not None else []
    except ValidationError as exc:
        raise AgentError("jobs must be a JSON array of up to 100 valid postings.") from exc
    report = await agent.run(pdf, listings)
    store.latest = SearchReport.model_validate(report.model_dump(exclude={"profile"}))
    return report
