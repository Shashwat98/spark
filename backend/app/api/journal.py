"""Think with me (P2-19, D-085): each question is an interactive job.

POST queues one (priority 10) and returns it; the app polls GET until it's done. No model
is called here: the worker writes the question. The answers live in the entry, on the
device; they come here only as the context for the next question.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.journal import ThinkIn, ThinkJobOut
from app.services import asking

router = APIRouter(prefix="/journal", tags=["journal"])

Session = Annotated[AsyncSession, Depends(get_session)]


@router.post("/think", status_code=202)
async def next_question(body: ThinkIn, session: Session) -> ThinkJobOut:
    job_input = {
        "entry_id": str(body.entry_id),
        "entry": body.entry,
        "turns": [turn.model_dump() for turn in body.turns],
    }
    job = await asking.start(session, "think_question", job_input)
    await session.commit()
    return ThinkJobOut.from_job(job)


@router.get("/think/{job_id}")
async def read_question(job_id: uuid.UUID, session: Session) -> ThinkJobOut:
    return ThinkJobOut.from_job(await asking.job_of(session, job_id, "think_question"))
