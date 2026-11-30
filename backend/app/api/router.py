from fastapi import APIRouter

from app.api.v1 import agent, health, jobs, resume

router = APIRouter(prefix="/api/v1")
for module in (health, resume, jobs, agent):
    router.include_router(module.router)
