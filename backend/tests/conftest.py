"""Test fixtures.

Tests never touch the dev database. A separate `<db>_test` database is dropped and
recreated at the start of every run and migrated to head, and the app's settings are
pointed at it before anything opens a connection.
"""

import asyncio
import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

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

# Tests use their own token, whatever .env says. Importing app.main above already read
# the settings once, so drop that cached copy.
TEST_TOKEN = "test-token-" + "x" * 40
os.environ["SPARK_API_TOKEN"] = TEST_TOKEN
get_settings.cache_clear()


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


@pytest.fixture(autouse=True)
async def _empty_tables_after_each_test(test_database: None) -> AsyncIterator[None]:
    """API tests commit for real; start every test from empty tables (settings are kept)."""
    yield
    async with get_engine().begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE areas, trackers, metrics, events, tasks, nodes, edges, attachments, "
                "chunks, extracts, jobs, radar_queries, sync_conflicts, link_suggestions, "
                "calendar_events, calendar_sync, google_auth"
            )
        )
        await conn.execute(
            text(
                "DELETE FROM settings"
                " WHERE key IN ('worker', 'radar', 'companion_note', 'goal_week_minutes')"
            )
        )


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


def _client(app: FastAPI, **kwargs: Any) -> AsyncClient:
    # https, because httpx (like browsers) won't send a Secure cookie over plain http.
    return AsyncClient(transport=ASGITransport(app=app), base_url="https://test", **kwargs)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    """An unauthenticated client."""
    async with _client(app) as c:
        yield c


@pytest.fixture
async def auth_client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    """A client that sends the API token as a bearer token."""
    async with _client(app, headers={"Authorization": f"Bearer {TEST_TOKEN}"}) as c:
        yield c
