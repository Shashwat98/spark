"""Today's companion note (P2-23, SCREENS §2.2, D-089).

`POST /companion/note {day}` answers at once with today's note when it still stands (the
same facts, or written under 2 hours ago); otherwise it queues `companion_note` and says
so, with the last note of the day meanwhile. The app polls `GET /companion/note/{job_id}`.
With nothing logged or kept yet this week there's no note: the device keeps a canned line.
No model is called here; the facts are SQL.
"""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.companion import NoteIn, NoteOut
from app.services import asking, companion

router = APIRouter(prefix="/companion", tags=["companion"])

Session = Annotated[AsyncSession, Depends(get_session)]


@router.post("/note")
async def todays_note(body: NoteIn, session: Session) -> NoteOut:
    found = await companion.facts(session, body.day)
    sha = companion.fingerprint(found)
    note = await companion.stored(session)
    today = note if note and note.get("day") == body.day.isoformat() else None
    if companion.fresh(note, body.day, sha, datetime.now(UTC)):
        return NoteOut(status="done", text=today["text"] if today else None)
    if not companion.has_news(found):
        return NoteOut(status="none")
    job_input = {"day": body.day.isoformat(), "facts": sha}
    if await companion.gave_up(session, job_input, datetime.now(UTC)):
        return NoteOut(status="none")  # it couldn't write a kind line for these facts lately
    job = await asking.start(session, "companion_note", job_input)
    await session.commit()
    return NoteOut(status="queued", job_id=job.id, text=today["text"] if today else None)


@router.get("/note/{job_id}")
async def read_note(job_id: uuid.UUID, session: Session) -> NoteOut:
    job = await asking.job_of(session, job_id, "companion_note")
    if job.status in ("queued", "running"):
        return NoteOut(status="queued", job_id=job.id)
    text = (job.output or {}).get("text") if job.status == "done" else None
    return NoteOut(status="done" if text else "none", job_id=job.id, text=text)
