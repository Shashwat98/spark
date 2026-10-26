"""Hybrid search and chat with notes (P2-10, D-076): both are interactive jobs.

POST queues one (priority 10) and returns it; the app polls GET until it's done. No model
is called here: the worker embeds the query and writes the answer.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.search import ChatIn, ChatJobOut, SearchIn, SearchJobOut
from app.services import asking

router = APIRouter(tags=["search"])

Session = Annotated[AsyncSession, Depends(get_session)]


@router.post("/search", status_code=202)
async def start_search(body: SearchIn, session: Session) -> SearchJobOut:
    job = await asking.start(session, "search", {"q": body.q, "limit": body.limit})
    await session.commit()
    return SearchJobOut.from_job(job)


@router.get("/search/{job_id}")
async def read_search(job_id: uuid.UUID, session: Session) -> SearchJobOut:
    return SearchJobOut.from_job(await asking.job_of(session, job_id, "search"))


@router.post("/chat/notes", status_code=202)
async def ask_notes(body: ChatIn, session: Session) -> ChatJobOut:
    job = await asking.start(session, "chat_notes", {"question": body.question})
    await session.commit()
    return ChatJobOut.from_job(job)


@router.get("/chat/notes/{job_id}")
async def read_answer(job_id: uuid.UUID, session: Session) -> ChatJobOut:
    return ChatJobOut.from_job(await asking.job_of(session, job_id, "chat_notes"))
