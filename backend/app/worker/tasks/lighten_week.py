"""`lighten_week`: a specific lighter week when next week looks tighter (P3-09, D-107).

Asked for by the app when the hours free next week are fewer than the plan's. One
interactive job that writes nothing: the device shows the lighter version with [Use the
lighter week] [Keep the full plan], and only a tap writes it (as the plan's next version,
each changed target remembering its `full` shape). It never lightens a plan by itself.

The model sees the weekly targets as `W1…` and answers with changes: the lighter week's
shape. The hours are counted here; a shape still over the free minutes is scaled down evenly
to fit (`goal_adjust.lighter`). An answer that can't be used (an unknown label, something
bigger) is asked once more with the error (D-069). A goal is personal: always the local model.
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.db import get_sessionmaker
from app.llm import prompts
from app.llm.structured import generate
from app.models import Node
from app.services import goal_adjust as adjust
from app.services import goal_proposals as proposals
from app.worker.handlers import InvalidOutput, JobContext, handler

Day = Literal["MO", "TU", "WE", "TH", "FR", "SA", "SU"]


class ChangeOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: str
    days: Annotated[list[Day], Field(min_length=1, max_length=7)] | None = None
    minutes_each: int | None = Field(default=None, ge=5, le=240)
    value: float | None = Field(default=None, gt=0)
    minutes_a_week: int | None = Field(default=None, ge=0, le=1200)


class LightenOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=200)]
    targets: Annotated[list[ChangeOut], Field(min_length=1, max_length=5)]


@handler("lighten_week", uses_llm=True)
async def lighten_week(ctx: JobContext) -> dict[str, Any]:
    free: int = ctx.input["free_minutes"]
    async with get_sessionmaker()() as session:
        goal = await session.get(Node, ctx.input["goal_id"])
        reason = adjust.skip_reason(goal)
        if reason is not None:
            return {"skipped": reason}
        assert goal is not None
        weekly = await adjust.weekly_targets(session, goal)
    if not weekly:
        return {"skipped": "nothing_weekly"}
    meta = goal.metadata_ or {}
    planned = sum(w.meta["est_minutes"] for w in weekly.values())
    values = {
        "outcome": meta["outcome"],
        "why": meta.get("why") or "(not said)",
        "weekly": "\n".join(f"- {adjust.weekly_line(k, w)}" for k, w in weekly.items()),
        "planned": str(planned),
        "free": str(free),
    }
    out = await generate(ctx, prompts.load("lighten_week"), values, LightenOut, private=True)
    try:
        summary = adjust.guard(out.summary, "summary")
        changes, before, after = adjust.lighter(weekly, [c.model_dump() for c in out.targets], free)
    except adjust.Refused as exc:
        raise InvalidOutput(str(exc)) from exc
    return {
        "goal_id": str(goal.id),
        "free_minutes": free,
        "planned_minutes": before,
        "lighter_minutes": after,
        "summary": summary,
        "targets": changes,
        "hours": proposals.hours(after),
    }
