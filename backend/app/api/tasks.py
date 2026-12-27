"""Tasks (P1-06). Thin: the rules live in app.services.tasks."""

import uuid
from collections.abc import Sequence
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Event, Task
from app.schemas.events import EventOut
from app.schemas.tasks import (
    TaskComplete,
    TaskCreate,
    TaskOut,
    TaskPatch,
    TaskStatus,
    TodayOut,
    TodayTask,
)
from app.services import tasks as service
from app.services.tasks import Occurrence

Session = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
async def list_tasks(
    session: Session, status: TaskStatus | None = None, area_id: uuid.UUID | None = None
) -> Sequence[Task]:
    return await service.list_tasks(session, status=status, area_id=area_id)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(body: TaskCreate, session: Session) -> Task:
    task = await service.create_task(session, body)
    await session.commit()
    return task


@router.get("/today")
async def today(session: Session, date: date | None = None) -> TodayOut:
    """Tasks for a day (default: the laptop's today) plus "Still open" one-off tasks.

    Send the phone's local date; the server's "today" can differ around midnight.
    """
    day = date or _local_today()
    today_rows, still_open = await service.tasks_for_day(session, day)
    return TodayOut(
        date=day,
        today=[_today_task(task, occurrence, done) for task, occurrence, done in today_rows],
        still_open=[_today_task(task, None, False) for task in still_open],
    )


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(task_id: uuid.UUID, session: Session) -> Task:
    return await service.get_task(session, task_id)


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(task_id: uuid.UUID, patch: TaskPatch, session: Session) -> Task:
    task = await service.update_task(session, task_id, patch)
    await session.commit()
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: uuid.UUID, session: Session) -> Response:
    """Tombstone (deleted_at)."""
    await service.delete_task(session, task_id)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{task_id}/complete", response_model=EventOut, status_code=status.HTTP_201_CREATED)
async def complete_task(task_id: uuid.UUID, body: TaskComplete, session: Session) -> Event:
    """Write a task_done event. Repeating tasks need the occurrence_date being completed."""
    event = await service.complete_task(session, task_id, body)
    await session.commit()
    return event


def _local_today() -> date:
    return date.today()


def _today_task(task: Task, occurrence: Occurrence | None, done: bool) -> TodayTask:
    fields = TaskOut.model_validate(task).model_dump()
    if occurrence is not None:
        fields |= {"start_time": occurrence.start_time, "est_minutes": occurrence.minutes}
    return TodayTask(
        **fields, occurrence_date=occurrence.original if occurrence else None, done=done
    )
