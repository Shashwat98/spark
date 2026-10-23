"""Attachment files (P2-09, D-075): the device uploads a file after its row has synced.

`PUT /attachments/{id}/file` takes the file as the raw request body, streamed to disk and
checked against the row's sha256 and size. The database transaction isn't held open
while a big file arrives over a slow link.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Attachment
from app.models.ingest import MAX_ATTACHMENT_BYTES
from app.schemas.attachments import AttachmentOut
from app.services import attachments
from app.services.common import get_live
from app.services.errors import Invalid, NotFound

router = APIRouter(prefix="/attachments", tags=["attachments"])

Session = Annotated[AsyncSession, Depends(get_session)]


@router.put("/{attachment_id}/file")
async def upload_file(
    attachment_id: uuid.UUID, request: Request, session: Session
) -> AttachmentOut:
    attachment = await attachments.for_upload(session, attachment_id)
    attachments.files_root()  # DATA_DIR must be set before anything is read
    declared = request.headers.get("content-length")
    if (
        declared
        and declared.isdigit()
        and int(declared) > min(attachment.size_bytes, MAX_ATTACHMENT_BYTES)
    ):
        raise Invalid("The file is bigger than its attachment says; attach it again.")
    path = attachments.existing_file(attachment)
    await session.commit()  # no transaction stays open while the file arrives
    if path is None:
        path = await attachments.receive(request.stream(), attachment)
    stored = await attachments.mark_stored(session, attachment_id, path)
    await session.commit()
    return AttachmentOut.model_validate(stored)


@router.get("/{attachment_id}/file")
async def download_file(attachment_id: uuid.UUID, session: Session) -> FileResponse:
    attachment = await get_live(session, Attachment, attachment_id)
    path = attachments.stored_file(attachment)
    if path is None:
        raise NotFound("That file hasn't reached the laptop yet.")
    return FileResponse(path, media_type=attachment.mime_type, filename=attachment.filename)
