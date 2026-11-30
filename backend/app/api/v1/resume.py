from fastapi import APIRouter, UploadFile

from app.api.dependencies import Agent, Config, Store, read_pdf
from app.schemas.api import ResumeAnalysis

router = APIRouter(prefix="/resume", tags=["resume"])


@router.post("/analyze", responses={413: {}, 415: {}, 502: {}, 503: {}})
async def analyze(file: UploadFile, agent: Agent, store: Store, settings: Config) -> ResumeAnalysis:
    """Extract a structured profile from an uploaded PDF."""
    profile = await agent.analyze(await read_pdf(file, settings))
    return ResumeAnalysis(profile=profile, resume_id=store.save_resume(profile))
