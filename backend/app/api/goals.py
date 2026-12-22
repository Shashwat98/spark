"""A goal's numbers (P3-03, D-101): `GET /goals/{id}/fit` for the worker's prompts. The
app computes the same numbers on the device (`lib/goalStats.ts`)."""

import datetime as dt
import uuid
from typing import Annotated

from dateutil.tz import tzlocal
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.goal_stats import Fit, GoalFitOut, WeekStats
from app.stats import goals as stats

router = APIRouter(prefix="/goals", tags=["goals"])

Session = Annotated[AsyncSession, Depends(get_session)]


@router.get("/{goal_id}/fit")
async def goal_fit(goal_id: uuid.UUID, session: Session, week: dt.date | None = None) -> GoalFitOut:
    """The plan's fit and a week's planned and done (this week, in the laptop's time zone,
    unless `week` names a day in another)."""
    day = week or dt.datetime.now(tzlocal()).date()
    start = stats.week_start_of(day)
    found = await stats.week(session, goal_id, start)
    return GoalFitOut(
        fit=Fit(**await stats.fit(session, goal_id, start)),
        week=WeekStats(week_start=start, **found),
    )
