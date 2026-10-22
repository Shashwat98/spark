"""Database engine and sessions."""

import asyncio
import logging
from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

log = logging.getLogger(__name__)

PING_TIMEOUT_SECONDS = 2.0


@lru_cache
def get_engine() -> AsyncEngine:
    return create_async_engine(get_settings().database_url, pool_pre_ping=True)


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def ping_db() -> bool:
    """True if Postgres answers `SELECT 1` within PING_TIMEOUT_SECONDS."""
    try:
        async with asyncio.timeout(PING_TIMEOUT_SECONDS):
            async with get_engine().connect() as conn:
                await conn.execute(text("SELECT 1"))
    except Exception as exc:  # health checks report, they never raise
        log.warning("Database ping failed: %s", exc)
        return False
    return True


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request. Routers commit; services only flush."""
    async with get_sessionmaker()() as session:
        yield session
