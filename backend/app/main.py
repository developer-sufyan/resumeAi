from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.agents.graph import JobAgent
from app.api.router import router
from app.core.config import Settings, get_settings
from app.core.errors import AgentError
from app.core.logging import configure_logging
from app.services.postgres_store import PostgresStore
from app.services.storage import MemoryStore


def create_app(settings: Settings | None = None, agent: JobAgent | None = None) -> FastAPI:
    configure_logging()
    app = FastAPI(title="AI Resume & Job Search Agent", version="1.0.0")
    app.state.settings = settings or get_settings()
    app.state.agent = agent or JobAgent(app.state.settings)
    dsn = app.state.settings.database_url
    app.state.store = PostgresStore(dsn.get_secret_value()) if dsn and dsn.get_secret_value().strip() else MemoryStore()
    app.include_router(router)

    @app.exception_handler(AgentError)
    async def handle_agent_error(request: Request, exc: AgentError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content={"detail": str(exc)})

    return app


app = create_app()
