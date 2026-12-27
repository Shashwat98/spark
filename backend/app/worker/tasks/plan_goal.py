"""`plan_goal`: propose a plan for a goal, or trim the current one (P3-05, D-095, D-103).

Queued by the app once a goal is whole (the conversation's done, P3-04) and has synced, and
again by **Trim it**. One interactive job:

1. **Ask** for 2–4 milestones, the weekly targets with their hours (a recurring action on
   some days, or a target on one of the person's metrics), and the first week's one-off
   actions, which may reuse an open task. Tasks and metrics are offered by label; the
   answer is validated (`PlanOut`, then the labels, then the plan engine's own checks) and
   retried once with the error (D-069).
2. **Fit:** the plan's hours a week (P3-03's `plan_minutes`) against the goal's. More than
   10% over (the owner's choice) → one more try at once, with "fit in {n} hours"; the
   lighter of the two is kept. A trim always carries that line, and sees the current
   proposal as the person left it, edits included.
   **Change** (P3-06, D-104) carries what the person would like changed, in their words: the
   model sees it with the current proposal and changes just that.
3. **Save** as suggested nodes (`services/goal_proposals.py`), replacing the unstarted
   proposal, and note on the goal what happened (`metadata.proposal`).

A goal is personal: always the local model (D-070). Numbers (hours, fit) come from code.
"""

import uuid
from dataclasses import replace
from datetime import date, datetime
from typing import Annotated, Any, Literal, Self

from dateutil.tz import tzlocal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.db import get_sessionmaker
from app.llm import prompts
from app.llm.structured import generate
from app.models import Node
from app.services import goal_proposals as proposals
from app.services import goals
from app.services.common import now as utcnow
from app.worker.handlers import InvalidOutput, JobContext, handler

Day = Literal["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=80)]


class MilestoneOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title


class ActionOut(BaseModel):
    """Recurring work: the days it happens on and how long each time. The week's minutes are
    worked out in code (the first real-model run read "minutes a week" as each time)."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    days: Annotated[list[Day], Field(min_length=1, max_length=7)]
    minutes_each: int = Field(ge=5, le=240)

    @model_validator(mode="after")
    def _each_day_once(self) -> Self:
        if len(set(self.days)) != len(self.days):
            raise ValueError("each day once")
        return self


class MetricTargetOut(BaseModel):
    """A target on one of the listed metrics, by its label ("M2"). Every field is required,
    so the model can't leave one out (P3-05's first real-model run did)."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    metric: str
    value: float = Field(gt=0)  # in its unit; minutes for a duration
    per: Literal["day", "week"]
    direction: Literal["at_least", "at_most"]
    minutes_a_week: int = Field(ge=0, le=1200)


class OnceOut(BaseModel):
    """One of the first week's actions, or an open task reused (its label, "T3")."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    minutes: int = Field(ge=5, le=600)
    task: str | None = None


class PlanOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    milestones: Annotated[list[MilestoneOut], Field(min_length=2, max_length=4)]
    actions: Annotated[list[ActionOut], Field(max_length=5)]
    metric_targets: Annotated[list[MetricTargetOut], Field(max_length=3)]
    first_week: Annotated[list[OnceOut], Field(max_length=5)]

    @model_validator(mode="after")
    def _one_to_five_a_week(self) -> Self:
        if not 1 <= len(self.actions) + len(self.metric_targets) <= 5:
            raise ValueError("1 to 5 weekly things in all (actions and metric targets)")
        return self


# ---------------------------------------------------------------- the prompt's text


def _lines(items: list[str], empty: str) -> str:
    return "\n".join(f"- {item}" for item in items) if items else empty


def current_text(ctx: proposals.Context) -> str:
    """The proposal as it stands, the person's edits included, for a trim."""
    by_id = {str(m.id): label for label, m in ctx.offered.metrics.items()}
    tasks = {str(t.id): label for label, t in ctx.offered.tasks.items()}
    milestones = [n.title for n in ctx.current if n.type == "milestone"]
    weekly, once = [], []
    for node in ctx.current:
        meta = node.metadata_ or {}
        if node.type != "target":
            continue
        if meta.get("kind") == "action":
            rule = meta.get("rrule") or ""
            days = "every day" if "DAILY" in rule else rule.rpartition("BYDAY=")[2] or "weekly"
            each = goals.minutes_each(meta["est_minutes"], rule) if rule else None
            weekly.append(f"{node.title}: {each or meta['est_minutes']} min each time, on {days}")
        elif meta.get("kind") == "metric":
            target = meta.get("target") or {}
            label = by_id.get(str(meta.get("metric_id")), "a metric")
            weekly.append(
                f"{node.title}: {label} {target.get('direction', 'at_least')} "
                f"{target.get('value')} per {target.get('per')}, {meta['est_minutes']} min a week"
            )
        else:
            reused = tasks.get(str(meta.get("task_id")))
            suffix = f" [{reused}]" if reused else ""
            once.append(f"{node.title}: {meta['est_minutes']} min{suffix}")
    return (
        "Milestones:\n"
        + _lines(milestones, "(none)")
        + "\nEvery week:\n"
        + _lines(weekly, "(none)")
        + "\nFirst week:\n"
        + _lines(once, "(none)")
    )


def variables(
    ctx: proposals.Context, *, today: str, budget: int | None, note: str | None = None
) -> dict[str, str]:
    meta = ctx.goal.metadata_ or {}
    metrics = []
    for label, metric in ctx.offered.metrics.items():
        unit = "minutes" if metric.type == proposals.DURATION else (metric.unit or "count")
        metrics.append(f"{label}: {ctx.offered.metric_names[label]} ({unit})")
    budget_line = (
        f"Make it lighter: fit everything in {proposals.hours(budget)} a week or less."
        if budget is not None
        else "(none)"
    )
    return {
        "today": today,
        "outcome": meta["outcome"],
        "why": meta.get("why") or "(not said)",
        "weeks": str(meta["weeks"]),
        "hours": proposals.hours(meta["weekly_minutes"]),
        "area": ctx.area or "(none)",
        "others": _lines(ctx.others, "(none)"),
        "tasks": _lines([f"{k}: {t.title}" for k, t in ctx.offered.tasks.items()], "(none)"),
        "metrics": _lines(metrics, "(none)"),
        "current": current_text(ctx) if ctx.current else "(none yet)",
        "budget": budget_line,
        "note": note or "(nothing: this is their first look)",
    }


# ---------------------------------------------------------------- one try


def checked(
    plan_ctx: proposals.Context, out: PlanOut, *, job_id: uuid.UUID, today: date
) -> tuple[goals.Plan, list[goals.Op]]:
    """The answer as a plan the engine accepts; InvalidOutput says what to fix."""
    try:
        plan = proposals.to_plan(plan_ctx, out.model_dump(), job_id=job_id, today=today)
        return plan, goals.build(plan, status="suggested")
    except proposals.UnknownLabel as exc:
        raise InvalidOutput(str(exc)) from exc
    except goals.PlanError as exc:
        raise InvalidOutput(f"the plan doesn't hold together: {exc}") from exc


async def propose(
    ctx: JobContext,
    plan_ctx: proposals.Context,
    *,
    today: str,
    budget: int | None,
    note: str | None = None,
) -> tuple[goals.Plan, list[goals.Op]]:
    """Ask once and check everything; InvalidOutput says what to fix."""
    prompt = prompts.load("plan_goal")
    values = variables(plan_ctx, today=today, budget=budget, note=note)
    out = await generate(ctx, prompt, values, PlanOut, private=True)
    return checked(plan_ctx, out, job_id=ctx.job_id, today=date.fromisoformat(today))


@handler("plan_goal", uses_llm=True)
async def plan_goal(ctx: JobContext) -> dict[str, Any]:
    trim = bool(ctx.input.get("trim"))
    note = ctx.input.get("note") or None  # "Change": what they'd like changed (D-104)
    today = datetime.now(tzlocal()).date().isoformat()
    async with get_sessionmaker()() as session:
        goal = await session.get(Node, ctx.input["goal_id"])
        reason = proposals.skip_reason(goal)
        if reason is not None:
            return {"skipped": reason}
        assert goal is not None
        plan_ctx = await proposals.context(session, goal)
        weekly: int = goal.metadata_["weekly_minutes"]
        if trim and not plan_ctx.current:
            trim = False  # nothing to trim: an ordinary proposal

        plan, ops = await propose(
            ctx, plan_ctx, today=today, budget=weekly if trim else None, note=note
        )
        planned = proposals.planned_minutes(plan)
        trimmed = False
        if proposals.over_slack(planned, weekly):
            # One lighter try at once, before anyone sees it (D-095). If it doesn't validate,
            # or isn't lighter, the first plan stands.
            retry = replace(ctx, previous_error=None)
            try:
                lighter, lighter_ops = await propose(
                    retry, plan_ctx, today=today, budget=weekly, note=note
                )
            except InvalidOutput:
                lighter = None
            finally:
                ctx.prompt = retry.prompt
            if lighter is not None and proposals.planned_minutes(lighter) < planned:
                plan, ops, planned = lighter, lighter_ops, proposals.planned_minutes(lighter)
                trimmed = True

        proposal = {
            "job_id": str(ctx.job_id),
            "at": utcnow().isoformat(),
            "planned_minutes": planned,
            "trim": trim,
            "note": note,
            "trimmed": trimmed,
            "over_budget": planned > weekly,
        }
        await proposals.save(session, plan_ctx, ops, proposal, utcnow())
        await session.commit()
    return {
        "goal_id": str(goal.id),
        "planned_minutes": planned,
        "weekly_minutes": weekly,
        "over_budget": planned > weekly,
        "trimmed": trimmed,
        "milestones": len(plan["milestones"]),
        "targets": len(plan["targets"]),
    }
