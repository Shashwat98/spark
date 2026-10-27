"""Importing journal files (P2-18, D-084): one file, one private journal entry.

The file is read and dated by `app/ingest/journal.py`. Then:

- **New:** a `journal_entry` node, private, created at the entry's date, unprocessed, and
  its ingestion is queued: chunked, summarised when long and embedded on the local model
  (D-083). It isn't linked to anything: imports reach the graph only through Distill.
- **Imported before** (the same file name and date give the same id): the text is updated
  if it changed and read again, else left alone. Never a duplicate.
- **Deleted in Spark since:** left out; an import doesn't bring it back.

`dry_run` answers what would happen without writing anything. The API and the laptop's
`just import-journal` both come here.
"""

import uuid
from dataclasses import dataclass, replace
from datetime import datetime, tzinfo
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.ingest import journal
from app.models import Node
from app.services import jobs as queue
from app.services.common import insert, now
from app.services.errors import Invalid
from app.services.nodes import capture_metadata

LAPTOP = "laptop"
SUPPORTED = ", ".join(sorted(journal.READERS))

Outcome = Literal["created", "updated", "unchanged", "skipped"]


@dataclass(frozen=True)
class Imported:
    filename: str
    outcome: Outcome
    reason: str | None = None
    node_id: uuid.UUID | None = None
    title: str | None = None
    written_at: datetime | None = None
    dated_by: journal.DatedBy | None = None


def ingest(node_id: uuid.UUID) -> queue.JobSpec:
    return queue.JobSpec(
        "ingest_node", {"node_id": str(node_id)}, dedupe_key=f"ingest_node:{node_id}"
    )


async def import_file(
    session: AsyncSession,
    filename: str,
    data: bytes,
    modified: datetime | None = None,
    *,
    dry_run: bool = False,
    tz: tzinfo | None = None,
) -> Imported:
    """Import one file. Flushes, never commits."""
    name = journal.base_name(filename)
    if not name:
        raise Invalid("A journal file needs its file name.")
    if len(data) > journal.MAX_IMPORT_BYTES:
        return Imported(name, "skipped", "It's over 2 MB, too big for a journal entry.")
    reader = journal.reader_for(name)
    if reader is None:
        return Imported(name, "skipped", f"Spark imports {SUPPORTED} files.")
    entry = journal.parse_entry(name, reader(data), modified, tz)
    if entry is None:
        return Imported(name, "skipped", "No date in its name, its first line or the file.")
    if not entry.body:
        return Imported(name, "skipped", "Nothing written in it.")

    node_id = entry.entry_id
    found = Imported(name, "created", None, node_id, entry.title, entry.written_at, entry.dated_by)
    existing = await session.get(Node, node_id)
    if existing is not None and existing.deleted_at is not None:
        return Imported(name, "skipped", "Deleted in Spark, so it stays out.", node_id)
    if existing is not None:
        if existing.body == entry.body:
            return replace(found, outcome="unchanged", title=existing.title)
        found = replace(found, outcome="updated", title=existing.title)
    if dry_run:
        return found

    at = now()
    if existing is None:
        await insert(
            session,
            Node(
                id=node_id,
                created_at=entry.written_at,
                updated_at=at,
                origin_device=LAPTOP,
                type="journal_entry",
                title=entry.title,
                body=entry.body,
                metadata_=capture_metadata("journal_entry", None, {})
                | {"imported": {"file": name, "dated_by": entry.dated_by, "time": entry.has_time}},
                private=True,
                status="active",
            ),
        )
    else:
        existing.body = entry.body
        existing.metadata_ = capture_metadata("journal_entry", None, existing.metadata_)
        existing.updated_at = at
        await session.flush()
    await queue.enqueue(session, ingest(node_id))
    return found
