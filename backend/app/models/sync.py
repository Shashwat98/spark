"""Server-only sync bookkeeping (DATA_MODEL.md, "Jobs, radar, sync")."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, Identity, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class SyncConflict(Base):
    """A row version that lost last-write-wins, kept for inspection."""

    __tablename__ = "sync_conflicts"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    table_name: Mapped[str | None]
    row_id: Mapped[uuid.UUID | None]
    kept: Mapped[dict[str, Any] | None]
    discarded: Mapped[dict[str, Any] | None]
    resolved_by: Mapped[str | None] = mapped_column(server_default="lww")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
