"""Events (P1-05). Thin: the rules live in app.services.events."""

import uuid
from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from pydantic import AwareDatetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Event
from app.schemas.events import EventCreate, EventKind, EventOut
from app.services import events as service

Session = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
async def create_event(body: EventCreate, session: Session) -> Event:
    """Log a metric value or a quick log. Values are checked against the metric's type."""
    event = await service.create_event(session, body)
    await session.commit()
    return event


@router.get("", response_model=list[EventOut])
async def list_events(
    session: Session,
    metric_id: uuid.UUID | None = None,
    kind: EventKind | None = None,
    start: Annotated[AwareDatetime | None, Query(alias="from")] = None,
    end: Annotated[AwareDatetime | None, Query(alias="to")] = None,
    limit: Annotated[int, Query(ge=1, le=10_000)] = 1000,
) -> Sequence[Event]:
    """Events oldest first, filtered by metric, kind and `ts` (`from` inclusive, `to` exclusive)."""
    return await service.list_events(
        session, metric_id=metric_id, kind=kind, start=start, end=end, limit=limit
    )


@router.get("/{event_id}", response_model=EventOut)
async def get_event(event_id: uuid.UUID, session: Session) -> Event:
    return await service.get_event(session, event_id)
