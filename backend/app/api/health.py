from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import APIRouter, Depends

from app.db import ping_db
from app.schemas.health import Health

router = APIRouter(tags=["health"])

DbPing = Callable[[], Awaitable[bool]]


def get_db_ping() -> DbPing:
    return ping_db


@router.get("/health")
async def health(db_ping: Annotated[DbPing, Depends(get_db_ping)]) -> Health:
    """Unauthenticated. The API is up if this answers; `db` says whether Postgres is."""
    return Health(status="ok", db="ok" if await db_ping() else "down")
