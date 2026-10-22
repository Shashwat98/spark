"""Sync (P1-08): push a client's outbox, pull what changed since its cursor."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.sync import MAX_PULL_PAGE, PullResult, PushRequest, PushResult
from app.services import sync as service

Session = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("/push")
async def push(body: PushRequest, session: Session) -> PushResult:
    """Upsert up to 500 rows with row-level last-write-wins on updated_at.

    Idempotent: re-sending a batch changes nothing. Clear `accepted` ids from the outbox;
    `rejected` ones couldn't be applied and come with a reason.
    """
    result = await service.push(session, body.changes)
    await session.commit()
    return result


@router.get("/pull")
async def pull(
    session: Session,
    cursor: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=MAX_PULL_PAGE)] = MAX_PULL_PAGE,
) -> PullResult:
    """Rows changed since `cursor` (tombstones included), oldest first, one page at a time."""
    changes, new_cursor, has_more = await service.pull(session, cursor, limit)
    return PullResult(changes=changes, cursor=new_cursor, has_more=has_more)
