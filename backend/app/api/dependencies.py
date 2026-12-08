from typing import Annotated

from fastapi import Depends, Request, UploadFile

from app.agents.graph import JobAgent
from app.core.config import Settings
from app.core.errors import AgentError
from app.services.storage import ResumeStore


def get_agent(request: Request) -> JobAgent:
    return request.app.state.agent


def get_store(request: Request) -> ResumeStore:
    return request.app.state.store


def api_settings(request: Request) -> Settings:
    return request.app.state.settings


Agent = Annotated[JobAgent, Depends(get_agent)]
Store = Annotated[ResumeStore, Depends(get_store)]
Config = Annotated[Settings, Depends(api_settings)]


async def read_pdf(file: UploadFile, settings: Settings) -> bytes:
    try:
        data = await file.read(settings.max_pdf_bytes + 1)
        if len(data) > settings.max_pdf_bytes:
            raise AgentError("The PDF exceeds the configured upload size limit.", 413)
        return data
    finally:
        await file.close()
