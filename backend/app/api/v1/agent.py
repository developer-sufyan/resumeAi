from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, UploadFile
from pydantic import Field, TypeAdapter, ValidationError

from app.api.dependencies import Agent, Config, Store, read_pdf
from app.core.errors import AgentError
from app.schemas.job import PostingInput
from app.schemas.matching import AgentReport, SearchReport

router = APIRouter(prefix="/agent", tags=["agent"])
postings = TypeAdapter(Annotated[list[PostingInput], Field(max_length=100)])


class AgentRunResponse(AgentReport):
    resume_id: UUID


@router.post("/run", responses={413: {}, 415: {}, 502: {}, 503: {}})
async def run(
    file: UploadFile, agent: Agent, store: Store, settings: Config,
    jobs: Annotated[str | None, Form(description="Optional JSON array of manually collected job postings")] = None,
    resume_id: Annotated[UUID | None, Form()] = None,
) -> AgentRunResponse:
    """Run PDF analysis, query generation, platform search and ranking."""
    pdf = await read_pdf(file, settings)
    try:
        listings = postings.validate_json(jobs) if jobs is not None else []
    except ValidationError as exc:
        raise AgentError("jobs must be a JSON array of up to 100 valid postings.") from exc
    report = await agent.run(pdf, listings)
    search = SearchReport.model_validate(report.model_dump(exclude={"profile"}))
    saved = await store.save_resume(report.profile, file.filename or "Resume.pdf", report.queries, resume_id, search)
    return AgentRunResponse(resume_id=saved.resume_id, **report.model_dump())
