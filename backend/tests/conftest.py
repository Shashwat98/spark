"""Test fixtures.

Tests never touch the dev database. A separate `<db>_test` database is dropped and
recreated at the start of every run and migrated to head, and the app's settings are
pointed at it before anything opens a connection.
"""

import asyncio
import os
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.main import create_app

BACKEND_DIR = Path(__file__).resolve().parents[1]


async def run_alembic(fn: str, revision: str) -> None:
    """Run `alembic <fn> <revision>` against the current DATABASE_URL.

    alembic/env.py calls asyncio.run(), so it has to run outside this event loop.
    """
    config = Config(BACKEND_DIR / "alembic.ini")
    await asyncio.to_thread(getattr(command, fn), config, revision)


def _clear_caches() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_sessionmaker.cache_clear()


@pytest.fixture(scope="session", autouse=True)
async def test_database() -> AsyncIterator[None]:
    dev_url = make_url(get_settings().database_url)
    test_url = dev_url.set(database=f"{dev_url.database}_test")

    admin = create_async_engine(dev_url, isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        await conn.execute(text(f'DROP DATABASE IF EXISTS "{test_url.database}" WITH (FORCE)'))
        await conn.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    await admin.dispose()

    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = test_url.render_as_string(hide_password=False)
    _clear_caches()
    await run_alembic("upgrade", "head")

    yield

    await get_engine().dispose()
    if previous is None:
        del os.environ["DATABASE_URL"]
    else:
        os.environ["DATABASE_URL"] = previous
    _clear_caches()


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """A session whose work is rolled back after the test."""
    async with get_engine().connect() as conn:
        trans = await conn.begin()
        async with AsyncSession(bind=conn, join_transaction_mode="create_savepoint") as s:
            yield s
        await trans.rollback()


@pytest.fixture
def app() -> FastAPI:
    return create_app()


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
