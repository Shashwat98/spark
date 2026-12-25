"""FastAPI app factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import (
    attachments,
    auth,
    calendar,
    companion,
    edges,
    events,
    export,
    goals,
    health,
    ingest,
    journal,
    links,
    llm,
    nodes,
    radar,
    search,
    settings,
    sync,
    tasks,
    tracking,
)
from app.auth import require_auth
from app.config import get_settings
from app.db import get_engine
from app.export.schedule import start_scheduler
from app.pwa import mount_pwa
from app.services.errors import DomainError


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    if get_settings().spark_api_token is None:
        raise RuntimeError(
            "SPARK_API_TOKEN is not set. Add it to .env; generate one with: "
            'python -c "import secrets; print(secrets.token_urlsafe(48))"'
        )
    scheduler = start_scheduler(get_settings())  # the nightly export (P1-18)
    yield
    if scheduler is not None:
        scheduler.shutdown(wait=False)
    await get_engine().dispose()


async def _domain_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


def create_app(pwa_dist: Path | None = None) -> FastAPI:
    """The API; with `pwa_dist`, also the built app for every other path (D-057)."""
    dev = get_settings().app_env == "dev"
    app = FastAPI(
        title="Spark",
        version="0.1.0",
        lifespan=lifespan,
        # Interactive docs only in dev (D-039). The schema stays reachable via app.openapi().
        docs_url="/docs" if dev else None,
        redoc_url=None,
        openapi_url="/openapi.json" if dev else None,
    )
    app.add_exception_handler(DomainError, _domain_error)
    app.include_router(health.router)

    # Every REST endpoint lives under /api (D-038) and requires auth, except login.
    app.include_router(auth.public_router, prefix="/api")
    app.include_router(calendar.public, prefix="/api")  # Google's way back (P3-10)
    api = APIRouter(prefix="/api", dependencies=[Depends(require_auth)])
    api.include_router(auth.router)
    api.include_router(tracking.areas)
    api.include_router(tracking.trackers)
    api.include_router(tracking.metrics)
    api.include_router(events.router)
    api.include_router(tasks.router)
    api.include_router(nodes.router)
    api.include_router(attachments.router)
    api.include_router(ingest.router)
    api.include_router(journal.router)
    api.include_router(edges.router)
    api.include_router(edges.graph)
    api.include_router(links.router)
    api.include_router(sync.router)
    api.include_router(settings.router)
    api.include_router(export.router)
    api.include_router(llm.router)
    api.include_router(companion.router)
    api.include_router(search.router)
    api.include_router(radar.router)
    api.include_router(goals.router)
    api.include_router(calendar.router)
    app.include_router(api)
    if pwa_dist is not None:
        mount_pwa(app, pwa_dist)  # last, so the API's routes win
    return app


app = create_app()
