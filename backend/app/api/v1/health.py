from fastapi import APIRouter

from app.api.dependencies import Config
from app.schemas.api import Health

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(settings: Config) -> Health:
    return Health(llm_configured=settings.llm_ready)
