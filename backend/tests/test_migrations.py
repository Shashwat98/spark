"""The migrations apply to an empty database and downgrade cleanly."""

from typing import Any

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_engine
from app.models import Base
from tests.conftest import run_alembic
from tests.factories import area, tracker

PHASE_1_TABLES = {
    "areas", "trackers", "metrics", "events", "tasks",
    "nodes", "edges", "sync_conflicts", "settings",
}  # fmt: skip
PHASE_2_TABLES = {
    "jobs", "chunks", "radar_queries", "attachments", "extracts", "link_suggestions",
}  # fmt: skip
PHASE_3_TABLES = {"calendar_events", "calendar_sync", "google_auth"}
EXPECTED_TABLES = PHASE_1_TABLES | PHASE_2_TABLES | PHASE_3_TABLES


async def _scalar(sql: str) -> Any:
    async with get_engine().connect() as conn:
        return await conn.scalar(text(sql))


async def _public_tables() -> set[str]:
    async with get_engine().connect() as conn:
        rows = await conn.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        )
        return {row[0] for row in rows} - {"alembic_version"}


async def test_downgrade_to_base_then_upgrade_again() -> None:
    assert await _public_tables() == EXPECTED_TABLES

    await run_alembic("downgrade", "base")
    assert await _public_tables() == set()
    assert await _scalar("SELECT to_regclass('server_seq')") is None
    assert await _scalar("SELECT to_regproc('set_server_seq')") is None

    await run_alembic("upgrade", "head")
    assert await _public_tables() == EXPECTED_TABLES


async def test_phase_2_downgrades_to_phase_1_and_back() -> None:
    await run_alembic("downgrade", "0002_serialise_server_seq")
    assert await _public_tables() == PHASE_1_TABLES
    assert await _scalar("SELECT count(*) FROM pg_extension WHERE extname = 'vector'") == 0

    await run_alembic("upgrade", "head")
    assert await _public_tables() == EXPECTED_TABLES
    assert await _scalar("SELECT count(*) FROM pg_extension WHERE extname = 'vector'") == 1
    assert await _scalar("SELECT to_regclass('ix_chunks_embedding_hnsw')") is not None
    assert await _scalar("SELECT to_regclass('ix_chunks_text_fts')") is not None


async def test_display_name_is_seeded() -> None:
    assert await _scalar("SELECT value FROM settings WHERE key = 'display_name'") == "Shash"


async def test_models_match_the_migrations() -> None:
    def diff(sync_conn: Connection) -> list[Any]:
        changes: list[Any] = compare_metadata(MigrationContext.configure(sync_conn), Base.metadata)
        return changes

    async with get_engine().connect() as conn:
        assert await conn.run_sync(diff) == []


async def test_tracker_cadence_days_must_match_cadence(session: AsyncSession) -> None:
    music = area()
    session.add(music)
    await session.flush()

    session.add(tracker(music.id, cadence="weekly", cadence_days=[3]))
    session.add(tracker(music.id, cadence="days", cadence_days=[1, 3, 5]))
    session.add(tracker(music.id, cadence="whenever"))
    await session.flush()

    invalid: list[dict[str, Any]] = [
        {"cadence": "weekly", "cadence_days": [1, 2]},
        {"cadence": "days", "cadence_days": None},
        {"cadence": "daily", "cadence_days": [1]},
        {"cadence": "days", "cadence_days": [0, 8]},
    ]
    for fields in invalid:
        savepoint = await session.begin_nested()
        session.add(tracker(music.id, **fields))
        try:
            await session.flush()
        except IntegrityError:
            await savepoint.rollback()
        else:
            raise AssertionError(f"accepted invalid cadence {fields}")


async def test_phase_3_downgrades_to_phase_2_and_back() -> None:
    await run_alembic("downgrade", "0007_link_suggestions")
    assert await _public_tables() == PHASE_1_TABLES | PHASE_2_TABLES
    assert (
        await _scalar(
            "SELECT count(*) FROM information_schema.columns"
            " WHERE table_name = 'tasks' AND column_name IN ('start_time', 'calendar')"
        )
        == 0
    )

    await run_alembic("upgrade", "head")
    assert await _public_tables() == EXPECTED_TABLES
    assert (
        await _scalar(
            "SELECT count(*) FROM pg_trigger WHERE tgname = 'calendar_events_set_server_seq'"
        )
        == 1
    )
