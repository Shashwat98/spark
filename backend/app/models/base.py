"""Declarative base and the syncable mixin shared by every table the phone can write."""

import uuid
from datetime import date, datetime
from typing import Any, ClassVar

from sqlalchemy import BigInteger, Date, DateTime, FetchedValue, MetaData, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

# Stable constraint names, so Alembic migrations stay readable and reversible.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# The global sequence behind every syncable row's server_seq (the pull cursor).
SERVER_SEQ_SEQUENCE = "server_seq"


def one_of(column: str, values: tuple[str, ...]) -> str:
    """SQL for a `text + check` enum (DATA_MODEL.md prefers these over Postgres enums)."""
    return f"{column} in ({', '.join(repr(v) for v in values)})"


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map: ClassVar[dict[Any, Any]] = {
        datetime: DateTime(timezone=True),
        date: Date,
        dict[str, Any]: JSONB,
        str: Text,
    }


class SyncableMixin:
    """Columns every syncable table carries (DATA_MODEL.md, "Conventions").

    `id` is generated on the client and never by the server. `server_seq` is set by a
    database trigger on every insert and update from the global `server_seq` sequence,
    so it can't be forgotten by a code path or chosen by a client.
    """

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, sort_order=-1)
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]
    deleted_at: Mapped[datetime | None]
    server_seq: Mapped[int] = mapped_column(
        BigInteger,
        server_default=FetchedValue(),
        server_onupdate=FetchedValue(),
        index=True,
    )
    origin_device: Mapped[str]

    @declared_attr.directive
    @classmethod
    def __mapper_args__(cls) -> dict[str, Any]:
        # Read the trigger-assigned server_seq back with RETURNING on insert and update.
        return {"eager_defaults": True}
