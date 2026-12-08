from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, UploadFile

from app.api.dependencies import Agent, Config, Store, read_pdf
from app.schemas.api import ResumeAnalysis

router = APIRouter(prefix="/resume", tags=["resume"])


@router.post("/analyze", responses={413: {}, 415: {}, 502: {}, 503: {}})
async def analyze(
    file: UploadFile, agent: Agent, store: Store, settings: Config,
    resume_id: Annotated[UUID | None, Form()] = None,
) -> ResumeAnalysis:
    """Extract a structured profile from an uploaded PDF."""
    profile = await agent.analyze(await read_pdf(file, settings))
    saved = await store.save_resume(profile, file.filename or "Resume.pdf", agent.resume_keywords(profile), resume_id)
    return ResumeAnalysis(profile=profile, resume_id=saved.resume_id, filename=saved.filename)


@router.get("/{resume_id}", responses={404: {}, 503: {}})
async def get_resume(resume_id: UUID, store: Store) -> ResumeAnalysis:
    saved = await store.get_resume(resume_id)
    return ResumeAnalysis(profile=saved.profile, resume_id=saved.resume_id, filename=saved.filename)
