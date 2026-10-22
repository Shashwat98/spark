"""server_seq: one global sequence, set by trigger on every insert and update."""

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Area
from tests.factories import area, tracker


async def test_server_seq_is_set_on_insert(session: AsyncSession) -> None:
    music = area()
    session.add(music)
    await session.flush()

    assert music.server_seq > 0


async def test_server_seq_increases_across_inserts_and_tables(session: AsyncSession) -> None:
    music = area("Music")
    session.add(music)
    await session.flush()
    health = area("Health")
    session.add(health)
    await session.flush()
    guitar = tracker(music.id)
    session.add(guitar)
    await session.flush()

    assert music.server_seq < health.server_seq < guitar.server_seq


async def test_server_seq_increases_on_orm_update(session: AsyncSession) -> None:
    music = area()
    health = area("Health")
    session.add_all([music, health])
    await session.flush()
    before = music.server_seq

    music.name = "Music and guitar"
    await session.flush()

    assert music.server_seq > before
    assert music.server_seq > health.server_seq


async def test_server_seq_increases_on_raw_sql_update(session: AsyncSession) -> None:
    music = area()
    session.add(music)
    await session.flush()
    before = music.server_seq

    await session.execute(update(Area).where(Area.id == music.id).values(name="Renamed"))
    after = await session.scalar(select(Area.server_seq).where(Area.id == music.id))

    assert after is not None
    assert after > before


async def test_client_supplied_server_seq_is_ignored(session: AsyncSession) -> None:
    music = area(server_seq=10**12)
    session.add(music)
    await session.flush()

    # The trigger overwrites it in the database. (The ORM object still holds the value it
    # was given, which is why sync code must never copy server_seq from a client row.)
    stored = await session.scalar(select(Area.server_seq).where(Area.id == music.id))
    assert stored != 10**12
    assert stored == await session.scalar(text("SELECT last_value FROM server_seq"))
