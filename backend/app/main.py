"""FastAPI app factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI

from app.api import auth, health
from app.auth import require_auth
from app.config import get_settings
from app.db import get_engine


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    if get_settings().spark_api_token is None:
        raise RuntimeError(
            "SPARK_API_TOKEN is not set. Add it to .env; generate one with: "
            'python -c "import secrets; print(secrets.token_urlsafe(48))"'
        )
    yield
    await get_engine().dispose()


def create_app() -> FastAPI:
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
    app.include_router(health.router)

    # Every REST endpoint lives under /api (D-038) and requires auth, except login.
    app.include_router(auth.public_router, prefix="/api")
    api = APIRouter(prefix="/api", dependencies=[Depends(require_auth)])
    api.include_router(auth.router)
    app.include_router(api)
    return app


app = create_app()
