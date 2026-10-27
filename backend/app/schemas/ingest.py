"""API schemas for importing journal files (P2-18, D-084)."""

import uuid
from typing import Literal

from pydantic import BaseModel

from app.schemas.common import UtcDatetime


class JournalImportOut(BaseModel):
    """What happened to one file: created, updated, unchanged, or skipped with a reason."""

    filename: str
    outcome: Literal["created", "updated", "unchanged", "skipped"]
    reason: str | None = None
    node_id: uuid.UUID | None = None
    title: str | None = None
    written_at: UtcDatetime | None = None
    dated_by: Literal["file_name", "heading", "modified"] | None = None
    dry_run: bool = False
