"""Goals on the laptop.

- `GET /goals/{id}/fit` (P3-03, D-101): a goal's numbers for the worker's prompts. The app
  computes the same numbers on the device (`lib/goalStats.ts`).
- `POST /goals/clarify` (P3-04, D-102): the next turn of the goal conversation, an
  interactive `goal_clarify` job the app polls with `GET /goals/clarify/{job_id}`. No model is
  called here. The turns live on the draft goal, on the device; they come here only as the
  context for the next question.
"""

import datetime as dt
import uuid
from typing import Annotated

from dateutil.tz import tzlocal
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.goal_clarify import ClarifyIn, ClarifyJobOut
from app.schemas.goal_stats import Fit, GoalFitOut, WeekStats
from app.services import asking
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


@router.post("/clarify", status_code=202)
async def next_turn(body: ClarifyIn, session: Session) -> ClarifyJobOut:
    job_input = {
        "goal_id": str(body.goal_id),
        "turns": [turn.model_dump(mode="json") for turn in body.turns],
    }
    job = await asking.start(session, "goal_clarify", job_input)
    await session.commit()
    return ClarifyJobOut.from_job(job)


@router.get("/clarify/{job_id}")
async def read_turn(job_id: uuid.UUID, session: Session) -> ClarifyJobOut:
    return ClarifyJobOut.from_job(await asking.job_of(session, job_id, "goal_clarify"))
