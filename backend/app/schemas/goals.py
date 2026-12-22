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

from app.services.tracking_rules import Target

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Minutes = Annotated[int, Field(ge=0, le=7 * 24 * 60)]  # per week
PlanVersion = Annotated[int, Field(ge=1)]
# Fields the conversation filled with a sensible default, shown as editable (SCREENS §10.2).
GoalField = Literal["outcome", "why", "weeks", "weekly_minutes", "area"]


class _Meta(BaseModel):
    model_config = ConfigDict(extra="ignore")


class GoalMeta(_Meta):
    outcome: Text  # "What would you like to be true in three months?"
    why: Text | None = None
    weeks: int = Field(ge=1, le=104)  # the timeframe: "Week 2 of 13"
    weekly_minutes: Minutes  # the hours the person can give this goal (D-094)
    plan_version: PlanVersion = 1
    starts_on: dt.date | None = None  # set by Start this plan
    paused_at: dt.datetime | None = None  # pausing needs no reason (D-098f)
    finished_at: dt.datetime | None = None  # a finished goal is also archived
    assumed: list[GoalField] = Field(default_factory=list)

    @model_validator(mode="after")
    def _finished_isnt_paused(self) -> Self:
        if self.finished_at is not None and self.paused_at is not None:
            raise ValueError("a finished goal isn't paused")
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

    @model_validator(mode="after")
    def _fits_its_kind(self) -> Self:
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
            if self.rrule is not None or self.task_id is not None:
                raise ValueError("a metric target has no task")
        return self


PLAN_METADATA: dict[str, type[_Meta]] = {
    "goal": GoalMeta,
    "milestone": MilestoneMeta,
    "target": TargetMeta,
}
