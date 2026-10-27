"""Importing journal files (P2-18, D-084).

`POST /ingest/journal-import?filename=…&modified=…` takes one file as the raw request body
(text or Markdown, up to 2 MB), like an attachment's upload (D-075): no multipart. The
app sends the files you pick one at a time; the laptop's `just import-journal` calls the
same service directly. `dry_run=true` says what
would happen without writing anything.
"""

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.ingest.journal import MAX_IMPORT_BYTES
from app.schemas.common import UtcDatetime
from app.schemas.ingest import JournalImportOut
from app.services import journal_import
from app.services.errors import Invalid

router = APIRouter(prefix="/ingest", tags=["ingest"])

Session = Annotated[AsyncSession, Depends(get_session)]
TOO_BIG = "That file is over 2 MB, too big for a journal entry."


async def _read_body(request: Request) -> bytes:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_IMPORT_BYTES:
        raise Invalid(TOO_BIG)
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_IMPORT_BYTES:
            raise Invalid(TOO_BIG)
    return bytes(data)


@router.post("/journal-import")
async def journal_import_file(
    request: Request,
    session: Session,
    filename: Annotated[str, Query(min_length=1, max_length=255)],
    modified: UtcDatetime | None = None,
    dry_run: bool = False,
) -> JournalImportOut:
    """One journal file in, one private entry out (or the reason it was skipped)."""
    data = await _read_body(request)
    result = await journal_import.import_file(session, filename, data, modified, dry_run=dry_run)
    if dry_run:
        await session.rollback()
    else:
        await session.commit()
    return JournalImportOut(**asdict(result), dry_run=dry_run)
