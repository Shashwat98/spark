"""Attachment files on the laptop (P2-09, D-075).

- Files live in `DATA_DIR/attachments/<sha256>.pdf`, named by their content, so a file
  attached twice is stored once. Never in Postgres.
- The row syncs first (D-068). Then the device uploads the file, which must match the
  row's sha256 and size; it's written to `.incoming` and moved into place only once it
  does. Uploading again is harmless.
- Once a file is in place, the node's ingestion is queued (its own dedupe key, so an
  ingest already running can't swallow it) and the PDF gets read.
- The laptop also keeps PDFs it downloads itself (an arXiv paper's, a PDF link's) with
  `keep_download`, as an attachment row with an id derived from the node and the file.

A tombstoned attachment keeps its file: nothing on a synced table is hard-deleted.
"""

import hashlib
import os
import uuid
from collections.abc import AsyncIterable
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Attachment, Node
from app.services import jobs as queue
from app.services.common import get_live, now
from app.services.errors import DomainError, Invalid, NotFound

FOLDER = "attachments"
INCOMING = ".incoming"
PDF = "application/pdf"
# Ids of attachments the laptop makes for PDFs it downloads: uuid5(node id / sha256).
DOWNLOADS_NAMESPACE = uuid.UUID("0b8f4d0e-7c1a-4a55-9f0e-3d6b2c9a7e14")
LAPTOP = "laptop"


class NoStorage(DomainError):
    status_code = 503


def files_root() -> Path:
    data_dir = get_settings().data_dir
    if data_dir is None:
        raise NoStorage("The laptop has nowhere to keep files yet: add DATA_DIR to its .env.")
    return data_dir


def storage_path_for(sha256: str, mime_type: str) -> str:
    """Where a file lives, relative to DATA_DIR."""
    return f"{FOLDER}/{sha256}{'.pdf' if mime_type == PDF else ''}"


def stored_file(attachment: Attachment) -> Path | None:
    """The attachment's file on disk, if it has arrived (and DATA_DIR is set)."""
    data_dir = get_settings().data_dir
    if attachment.storage_path is None or data_dir is None:
        return None
    path = data_dir / attachment.storage_path
    return path if path.is_file() else None


def existing_file(attachment: Attachment) -> str | None:
    """The storage path of a file with the same content that's already here (de-duplication)."""
    path = storage_path_for(attachment.sha256, attachment.mime_type)
    return path if (files_root() / path).is_file() else None


async def node_pdf(session: AsyncSession, node_id: uuid.UUID) -> Attachment | None:
    """The node's PDF whose file has arrived, the newest if there are several."""
    rows = await session.scalars(
        select(Attachment)
        .where(
            Attachment.node_id == node_id,
            Attachment.deleted_at.is_(None),
            Attachment.mime_type == PDF,
            Attachment.storage_path.is_not(None),
        )
        .order_by(Attachment.created_at.desc())
    )
    return next((a for a in rows if stored_file(a) is not None), None)


async def for_upload(session: AsyncSession, attachment_id: uuid.UUID) -> Attachment:
    try:
        return await get_live(session, Attachment, attachment_id)
    except NotFound:
        raise NotFound(
            "That attachment isn't on the laptop yet: its row syncs before its file."
        ) from None


def _place(incoming: Path, sha256: str, mime_type: str) -> str:
    """Move a checked file into place (or drop it if the same file is already there)."""
    path = storage_path_for(sha256, mime_type)
    final = files_root() / path
    if final.is_file():
        incoming.unlink()
    else:
        os.replace(incoming, final)
    return path


def _incoming() -> Path:
    folder = files_root() / FOLDER / INCOMING
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{uuid.uuid4().hex}.part"


async def receive(chunks: AsyncIterable[bytes], attachment: Attachment) -> str:
    """Write an uploaded file, check it against its row, and move it into place."""
    incoming = _incoming()
    digest = hashlib.sha256()
    size = 0
    try:
        with incoming.open("wb") as out:
            async for chunk in chunks:
                size += len(chunk)
                if size > attachment.size_bytes:
                    raise Invalid("The file is bigger than its attachment says; attach it again.")
                digest.update(chunk)
                out.write(chunk)
        if size != attachment.size_bytes or digest.hexdigest() != attachment.sha256:
            raise Invalid("The file doesn't match its attachment (size or sha256); send it again.")
        return _place(incoming, attachment.sha256, attachment.mime_type)
    finally:
        incoming.unlink(missing_ok=True)


def ingest_after_upload(node_id: uuid.UUID) -> queue.JobSpec:
    return queue.JobSpec(
        "ingest_node", {"node_id": str(node_id)}, dedupe_key=f"ingest_node:{node_id}:file"
    )


async def mark_stored(
    session: AsyncSession, attachment_id: uuid.UUID, storage_path: str
) -> Attachment:
    """Record that the file has arrived and queue the node's ingestion."""
    attachment = await get_live(session, Attachment, attachment_id)
    if attachment.storage_path != storage_path:
        attachment.storage_path = storage_path  # server-owned: updated_at stays the device's
    node = await session.get(Node, attachment.node_id)
    if node is not None and node.deleted_at is None:
        await queue.enqueue(session, ingest_after_upload(node.id))
    await session.flush()
    return attachment


def write_download(data: bytes, mime_type: str = PDF) -> tuple[str, str]:
    """Keep a file the laptop downloaded. Returns (sha256, storage path). Blocking."""
    sha256 = hashlib.sha256(data).hexdigest()
    incoming = _incoming()
    try:
        incoming.write_bytes(data)
        return sha256, _place(incoming, sha256, mime_type)
    finally:
        incoming.unlink(missing_ok=True)


async def keep_download(
    session: AsyncSession,
    node: Node,
    *,
    sha256: str,
    storage_path: str,
    size: int,
    filename: str,
    mime_type: str = PDF,
) -> Attachment:
    """The attachment row for a file the laptop downloaded for this node (made once)."""
    attachment_id = uuid.uuid5(DOWNLOADS_NAMESPACE, f"{node.id}/{sha256}")
    attachment = await session.get(Attachment, attachment_id)
    if attachment is None:
        at = now()
        attachment = Attachment(
            id=attachment_id,
            created_at=at,
            updated_at=at,
            origin_device=LAPTOP,
            node_id=node.id,
            filename=filename[:255],
            mime_type=mime_type,
            size_bytes=size,
            sha256=sha256,
            storage_path=storage_path,
        )
        session.add(attachment)
    elif attachment.storage_path != storage_path:
        attachment.storage_path = storage_path
    await session.flush()
    return attachment
