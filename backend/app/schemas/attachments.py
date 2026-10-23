"""API schemas for attachments (file metadata; the file uploads separately, P2-09)."""

import uuid
from typing import Annotated

from pydantic import Field, StringConstraints

from app.models.ingest import MAX_ATTACHMENT_BYTES
from app.schemas.tracking import SyncableOut

Filename = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
MimeType = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
SizeBytes = Annotated[int, Field(ge=0, le=MAX_ATTACHMENT_BYTES)]


class AttachmentOut(SyncableOut):
    node_id: uuid.UUID
    filename: str
    mime_type: str
    size_bytes: int
    sha256: str
    storage_path: str | None  # set by the laptop once the file has arrived
