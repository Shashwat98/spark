"""The research radar (P2-13, ARCHITECTURE §8, D-079): run it now, its status, its matches.

Running queues a `radar_fetch` job; nothing here reaches arXiv, Semantic Scholar or a
model. The nightly run is the worker's.
"""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models.jobs import PRIORITY_POST_SYNC
from app.schemas.radar import MatchOut, RadarStatusOut
from app.services import radar

router = APIRouter(prefix="/radar", tags=["radar"])

Session = Annotated[AsyncSession, Depends(get_session)]


@router.post("/run", status_code=202)
async def run_now(session: Session) -> RadarStatusOut:
    """Settings' "Check for papers now". A run already waiting is reused."""
    await radar.start_run(session, "manual", PRIORITY_POST_SYNC)
    await session.commit()
    return RadarStatusOut(**await radar.status(session))


@router.get("/status")
async def read_status(session: Session) -> RadarStatusOut:
    return RadarStatusOut(**await radar.status(session))


@router.get("/matches")
async def list_matches(
    session: Session,
    status: Literal["new", "kept", "dismissed"] | None = None,
    idea_id: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[MatchOut]:
    found = await radar.matches(session, status=status, idea_id=idea_id, limit=limit)
    return [MatchOut(**m.as_json()) for m in found]
