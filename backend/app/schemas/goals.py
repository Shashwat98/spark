"""Goal plans as nodes (Phase 3, D-098a): the metadata of `goal`, `milestone` and `target`.

A plan is a `goal` node plus `milestone` and `target` nodes linked to it with `part_of`
edges. A proposal from the LLM is the same nodes with `status = 'suggested'`; Start makes
them `active` (on the device, so a hand-written plan starts offline). An adjust that changes
the plan writes `plan_version + 1` and archives the targets it replaces.

These models check the type-specific keys only; every node's metadata also carries the
general keys (`processed`, `unresolved_links`), which they ignore.
"""

import datetime as dt
import uuid
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.schemas.settings import Colour
from app.services.tracking_rules import Target

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
# A slot's time of day, to the minute, in the laptop's zone (P3-13).
Clock = Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
Minutes = Annotated[int, Field(ge=0, le=7 * 24 * 60)]  # per week
PlanVersion = Annotated[int, Field(ge=1)]
# Fields the conversation filled with a sensible default, shown as editable (SCREENS §10.2).
GoalField = Literal["outcome", "why", "weeks", "weekly_minutes", "area"]
# What a companion question in the goal conversation asks about (P3-04). `week_total` is
# "hours a week for all goals", asked once (D-094).
ClarifyAsks = Literal["outcome", "timeframe", "why", "weekly_hours", "week_total"]
MAX_QUESTIONS = 6  # SCREENS §10.2 (D-098f)
Reply = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Answer = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]


class _Meta(BaseModel):
    model_config = ConfigDict(extra="ignore")


class ClarifyTurn(_Meta):
    """One companion question and the person's answer (None until answered; "" skipped)."""

    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=220)]
    asks: ClarifyAsks
    replies: list[Reply] = Field(default_factory=list, max_length=4)
    answer: Answer | None = None


class Clarify(_Meta):
    """The goal conversation so far (P3-04, D-102). The device writes it, like Think with me's
    turns; the laptop only proposes the next question."""

    turns: list[ClarifyTurn] = Field(default_factory=list, max_length=MAX_QUESTIONS)
    done: bool = False


class GoalMeta(_Meta):
    """A goal. While `draft`, it's still being talked through (P3-04, D-102): the outcome,
    timeframe and hours may be missing, and it can't start; the graph doesn't show it."""

    draft: bool = False
    clarify: Clarify | None = None
    outcome: Text | None = None  # "What would you like to be true in three months?"
    why: Text | None = None
    weeks: int | None = Field(default=None, ge=1, le=104)  # the timeframe: "Week 2 of 13"
    weekly_minutes: Minutes | None = None  # the hours the person can give this goal (D-094)
    plan_version: PlanVersion = 1
    starts_on: dt.date | None = None  # set by Start this plan
    paused_at: dt.datetime | None = None  # pausing needs no reason (D-098f)
    finished_at: dt.datetime | None = None  # a finished goal is also archived
    assumed: list[GoalField] = Field(default_factory=list)
    # "Give these times in my week" (P3-13, D-113): off leaves every action untimed.
    give_times: bool = True
    colour: Colour | None = None  # on the calendar grid (P3-14, D-114); None: no colour

    @model_validator(mode="after")
    def _finished_isnt_paused(self) -> Self:
        if self.finished_at is not None and self.paused_at is not None:
            raise ValueError("a finished goal isn't paused")
        return self

    @model_validator(mode="after")
    def _whole_unless_draft(self) -> Self:
        if self.draft:
            if self.starts_on is not None:
                raise ValueError("a draft goal hasn't started")
        elif self.outcome is None or self.weeks is None or self.weekly_minutes is None:
            raise ValueError("a goal needs its outcome, weeks and weekly_minutes")
        return self


class MilestoneMeta(_Meta):
    goal_id: uuid.UUID
    plan_version: PlanVersion
    period_start: dt.date  # the month it belongs to, as dates
    period_end: dt.date
    est_minutes: Minutes | None = None

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.period_end < self.period_start:
            raise ValueError("period_end is before period_start")
        return self


class FullShape(BaseModel):
    """A weekly target's shape before a lighter week (P3-09, D-107), so a later adjust can
    offer it back ("Back to the full plan")."""

    model_config = ConfigDict(extra="forbid")

    est_minutes: Minutes
    rrule: str | None = None  # an action's
    target: Target | None = None  # a metric target's


class TargetMeta(_Meta):
    """A piece of the plan: a recurring action, a one-off action, or a metric target.

    - `action`: recurring work (an `rrule`, daily or weekly). Start creates its task and
      sets `task_id`; `est_minutes` is its hours a week.
    - `once`: a one-off action for a week (`due_date`, else the day the plan starts), or an
      existing open task the plan reuses (`task_id`, linked, not copied; SCREENS §10.3).
      `est_minutes` is its whole length.
    - `metric`: a target on an existing metric. It remembers the metric's earlier target
      (`previous_target`, None when it had none) so pausing or finishing the goal can put
      it back (D-098b).

    An action or a one-off can have a slot (P3-13, D-113): `start_time`, with its `rrule` or
    `due_date`. Before Start it's there only when the person set it; Start writes every slot
    it placed. `no_time` is a slot the person cleared, so none is placed.
    """

    goal_id: uuid.UUID
    milestone_id: uuid.UUID | None = None
    plan_version: PlanVersion
    kind: Literal["action", "once", "metric"]
    est_minutes: Minutes  # minutes a week (action, metric) or in all (once)
    # kind == "action" or "once"
    rrule: str | None = None  # action only
    due_date: dt.date | None = None  # once only
    task_id: uuid.UUID | None = None
    # kind == "metric"
    metric_id: uuid.UUID | None = None
    target: Target | None = None
    previous_target: Target | None = None
    # Set by Use the lighter week (P3-09): the weekly shape it had before.
    full: FullShape | None = None
    # A slot (P3-13), action or once.
    start_time: Clock | None = None
    no_time: bool | None = None

    @model_validator(mode="after")
    def _fits_its_kind(self) -> Self:
        if self.start_time is not None and self.no_time:
            raise ValueError("a cleared slot has no time")
        if self.kind == "once" and self.full is not None:
            raise ValueError("only a weekly target has a full shape")
        if self.kind != "metric" and (self.metric_id is not None or self.target is not None):
            raise ValueError("an action has no metric")
        if self.kind != "once" and self.due_date is not None:
            raise ValueError("only a one-off action has a due_date")
        if self.kind == "action" and self.rrule is None and self.task_id is None:
            raise ValueError("a recurring action needs a repeat rule or its task")
        if self.kind == "once" and self.rrule is not None:
            raise ValueError("a one-off action doesn't repeat")
        if self.kind == "metric":
            if self.metric_id is None or self.target is None:
                raise ValueError("a metric target needs metric_id and target")
            if self.start_time is not None:
                raise ValueError("a metric target has no slot")
            if self.rrule is not None or self.task_id is not None:
                raise ValueError("a metric target has no task")
        return self


PLAN_METADATA: dict[str, type[_Meta]] = {
    "goal": GoalMeta,
    "milestone": MilestoneMeta,
    "target": TargetMeta,
}
