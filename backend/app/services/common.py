"""Helpers shared by the services for syncable rows."""

import uuid
from datetime import UTC, datetime
from typing import TypedDict

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import SyncableMixin
from app.schemas.tracking import SyncableCreate
from app.services.errors import Conflict, NotFound


def now() -> datetime:
    return datetime.now(UTC)


class Stamps(TypedDict):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    origin_device: str


def stamps(body: SyncableCreate) -> Stamps:
    """The syncable columns for a new row: the client's id, and its times or now."""
    created = body.created_at or now()
    return {
        "id": body.id,
        "created_at": created,
        "updated_at": body.updated_at or created,
        "origin_device": body.origin_device,
    }


async def get_live[Row: SyncableMixin](
    session: AsyncSession, model: type[Row], row_id: uuid.UUID
) -> Row:
    """The row, unless it doesn't exist or is tombstoned (NotFound)."""
    row = await session.get(model, row_id)
    if row is None or row.deleted_at is not None:
        raise NotFound(f"{model.__name__} {row_id} doesn't exist.")
    return row


async def insert(session: AsyncSession, row: SyncableMixin) -> None:
    """Add a new row; an id that already exists (even tombstoned) is a Conflict."""
    if await session.get(type(row), row.id) is not None:
        raise Conflict(f"A {type(row).__name__.lower()} with id {row.id} already exists.")
    session.add(row)
    await session.flush()


async def tombstone[Row: SyncableMixin](
    session: AsyncSession, model: type[Row], row_id: uuid.UUID
) -> None:
    row = await get_live(session, model, row_id)
    row.deleted_at = row.updated_at = now()
    await session.flush()
