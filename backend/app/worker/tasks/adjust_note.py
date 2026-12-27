"""`adjust_note`: Weekly adjust's note and next week's one-offs (P3-09, SCREENS §10.4, D-107).

Asked for by the app when Weekly adjust opens (the goal and the device synced first). One
interactive job that writes nothing: the device shows the note, offers the one-offs as
keep / change / skip, and writes the next plan version itself on one tap.

The week's numbers come from SQL (`stats.week` with its items); the model only narrates
them. A note with a guilt word, or a task label that wasn't offered, goes back once with
the error (D-069). A week with nothing done gets a fixed note instead (D-116). A goal is
personal: always the local model.
"""

from datetime import date
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.db import get_sessionmaker
from app.llm import prompts
from app.llm.structured import generate
from app.models import Node
from app.services import goal_adjust as adjust
from app.services import goal_proposals as proposals
from app.worker.handlers import InvalidOutput, JobContext, handler
from app.worker.tasks.plan_goal import OnceOut, _lines

Note = Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=320)]


class AdjustOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: Note
    next_week: Annotated[list[OnceOut], Field(max_length=adjust.MAX_NEXT)]


def totals(week: dict[str, Any]) -> str:
    """The week's totals, from SQL. With nothing done they're left out: a "0 of 11" invites
    the model to count what didn't happen (the real-model check, D-107)."""
    if not week["things_done"]:
        return "(not given this week: look ahead to next week instead)"
    return (
        f"{proposals.hours(week['planned_minutes'])} planned, about "
        f"{proposals.hours(week['done_minutes'])} done "
        f"({week['things_done']} of {week['things']} things)"
    )


def variables(ctx: proposals.Context, facts: adjust.NoteFacts, week_start: date) -> dict[str, str]:
    meta = ctx.goal.metadata_ or {}
    week = facts.week
    weekly = [
        f"{n.title} ({proposals.hours(n.metadata_['est_minutes'])} a week)"
        for n in ctx.current
        if n.type == "target" and (n.metadata_ or {}).get("kind") != "once"
    ]
    return {
        "outcome": meta["outcome"],
        "why": meta.get("why") or "(not said)",
        "week_number": str(week["week_number"] or 1),
        "weeks": str(week["weeks"]),
        "week_start": week_start.isoformat(),
        "lines": _lines(facts.lines, "(nothing was planned this week)"),
        "totals": totals(week),
        "open_once": _lines(facts.open_once, "(none)"),
        "weekly": _lines(weekly, "(none)"),
        "tasks": _lines([f"{k}: {t.title}" for k, t in ctx.offered.tasks.items()], "(none)"),
    }


def checked(
    ctx: proposals.Context, facts: adjust.NoteFacts, out: AdjustOut
) -> tuple[str, list[dict[str, Any]]]:
    """The note and next week's one-offs; InvalidOutput says what to fix."""
    week, meta = facts.week, ctx.goal.metadata_ or {}
    allowed = [
        *facts.lines,
        totals(week),
        str(week["week_number"]),
        str(week["weeks"]),
        meta["outcome"],  # "Run 5 km"
        meta.get("why") or "",
    ]
    try:
        if week["things_done"]:
            note = adjust.guard(out.note, "note")
            adjust.numbers_from(note, "\n".join(allowed))
        else:
            note = adjust.QUIET_NOTE
        return note, adjust.next_week(ctx, [o.model_dump() for o in out.next_week])
    except adjust.Refused as exc:
        raise InvalidOutput(str(exc)) from exc


@handler("adjust_note", uses_llm=True)
async def adjust_note(ctx: JobContext) -> dict[str, Any]:
    week_start = date.fromisoformat(ctx.input["week_start"])
    async with get_sessionmaker()() as session:
        goal = await session.get(Node, ctx.input["goal_id"])
        reason = adjust.skip_reason(goal)
        if reason is not None:
            return {"skipped": reason}
        assert goal is not None
        plan_ctx = adjust.without_own_tasks(await proposals.context(session, goal))
        facts = await adjust.note_facts(session, goal, week_start)
    prompt = prompts.load("adjust_note")
    out = await generate(
        ctx, prompt, variables(plan_ctx, facts, week_start), AdjustOut, private=True
    )
    note, proposed = checked(plan_ctx, facts, out)
    week = facts.week
    return {
        "goal_id": str(goal.id),
        "week_start": week_start.isoformat(),
        "note": note,
        "next_week": proposed,
        "planned_minutes": week["planned_minutes"],
        "done_minutes": week["done_minutes"],
        "things": week["things"],
        "things_done": week["things_done"],
    }
