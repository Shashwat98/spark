"""Goals on the laptop.

- `GET /goals/{id}/fit` (P3-03, D-101): a goal's numbers for the worker's prompts. The app
  computes the same numbers on the device (`lib/goalStats.ts`).
- `POST /goals/clarify` (P3-04, D-102): the next turn of the goal conversation, an
  interactive `goal_clarify` job the app polls with `GET /goals/clarify/{job_id}`. No model is
  called here. The turns live on the draft goal, on the device; they come here only as the
  context for the next question.
- `POST /goals/{id}/plan` (P3-05, D-103): propose the goal's plan, or trim it, as an
  interactive `plan_goal` job the app polls with `GET /goals/plan/{job_id}`. The proposal is
  written as suggested nodes, which reach the device by sync; the goal must have synced first.
- `POST /goals/{id}/adjust-note` and `POST /goals/{id}/lighten` (P3-09, D-107): Weekly
  adjust's note and next week's one-offs, and a lighter week, as interactive jobs the app
  polls (`GET /goals/adjust-note/{job_id}`, `GET /goals/lighten/{job_id}`). They write
  nothing: the device writes the plan's next version on one tap.
"""

import datetime as dt
import uuid
from typing import Annotated

from dateutil.tz import tzlocal
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Node
from app.schemas.goal_adjust import AdjustNoteIn, AdjustNoteJobOut, LightenIn, LightenJobOut
from app.schemas.goal_clarify import ClarifyIn, ClarifyJobOut
from app.schemas.goal_plan import PlanIn, PlanJobOut
from app.schemas.goal_stats import Fit, GoalFitOut, WeekStats
from app.services import asking
from app.services import goal_adjust as adjusting
from app.services import goal_proposals as proposals
from app.services.errors import Conflict, NotFound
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


_NOT_YET = {
    "draft": "That goal is still being talked through.",
    "started": "That plan has already started.",
}


@router.post("/{goal_id}/plan", status_code=202)
async def propose_plan(goal_id: uuid.UUID, body: PlanIn, session: Session) -> PlanJobOut:
    """Queue a proposal (or, with `trim`, a lighter one) for a whole goal not yet started."""
    reason = proposals.skip_reason(await session.get(Node, goal_id))
    if reason == "gone":
        raise NotFound(f"Goal {goal_id} isn't on the laptop yet; sync, then ask again.")
    if reason is not None:
        raise Conflict(_NOT_YET[reason])
    job_input = {"goal_id": str(goal_id), "trim": body.trim, "note": body.note or None}
    job = await asking.start(session, "plan_goal", job_input)
    await session.commit()
    return PlanJobOut.from_job(job)


@router.get("/plan/{job_id}")
async def read_plan(job_id: uuid.UUID, session: Session) -> PlanJobOut:
    return PlanJobOut.from_job(await asking.job_of(session, job_id, "plan_goal"))


_NOT_RUNNING = {
    "not_started": "That plan hasn't started yet.",
    "finished": "That goal is finished.",
}


async def _adjustable(session: AsyncSession, goal_id: uuid.UUID) -> None:
    reason = adjusting.skip_reason(await session.get(Node, goal_id))
    if reason == "gone":
        raise NotFound(f"Goal {goal_id} isn't on the laptop yet; sync, then ask again.")
    if reason is not None:
        raise Conflict(_NOT_RUNNING[reason])


@router.post("/{goal_id}/adjust-note", status_code=202)
async def ask_adjust_note(
    goal_id: uuid.UUID, body: AdjustNoteIn, session: Session
) -> AdjustNoteJobOut:
    """Queue Weekly adjust's note and next week's one-offs for a running or paused goal."""
    await _adjustable(session, goal_id)
    week_start = stats.week_start_of(body.week_start)
    job_input = {"goal_id": str(goal_id), "week_start": week_start.isoformat()}
    job = await asking.start(session, "adjust_note", job_input)
    await session.commit()
    return AdjustNoteJobOut.from_job(job)


@router.get("/adjust-note/{job_id}")
async def read_adjust_note(job_id: uuid.UUID, session: Session) -> AdjustNoteJobOut:
    return AdjustNoteJobOut.from_job(await asking.job_of(session, job_id, "adjust_note"))


@router.post("/{goal_id}/lighten", status_code=202)
async def ask_lighten(goal_id: uuid.UUID, body: LightenIn, session: Session) -> LightenJobOut:
    """Queue a lighter week for a goal whose hours free next week are fewer than its plan's."""
    await _adjustable(session, goal_id)
    job_input = {"goal_id": str(goal_id), "free_minutes": body.free_minutes}
    job = await asking.start(session, "lighten_week", job_input)
    await session.commit()
    return LightenJobOut.from_job(job)


@router.get("/lighten/{job_id}")
async def read_lighten(job_id: uuid.UUID, session: Session) -> LightenJobOut:
    return LightenJobOut.from_job(await asking.job_of(session, job_id, "lighten_week"))
