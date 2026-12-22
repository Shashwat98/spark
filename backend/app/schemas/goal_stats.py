"""A goal's numbers (P3-03): `GET /goals/{id}/fit`, for the worker's prompts."""

import datetime as dt
import uuid
from typing import Literal

from pydantic import BaseModel


class WeekItem(BaseModel):
    """One target's part of the week (P3-09's "Planned and done")."""

    target_id: uuid.UUID
    title: str
    kind: Literal["action", "once", "metric"]
    planned_minutes: int
    done_minutes: int
    things: int
    things_done: int


class WeekStats(BaseModel):
    week_start: dt.date  # the Monday
    week_number: int | None  # None before the plan starts
    weeks: int | None  # None in a draft goal
    days: int  # the week's days the goal was running
    planned_minutes: int
    done_minutes: int
    things: int  # occurrences, one-offs, and metric target days or weeks
    things_done: int
    line: str | None  # "Week 2 of 13 · 3 of 5 this week"
    items: list[WeekItem] = []  # per target, in the plan's order; sums to the totals


class Fit(BaseModel):
    planned_minutes: int  # the plan's hours a week
    goal_minutes: int  # the hours given to this goal
    over_minutes: int  # how far the plan passes them
    all_goals_minutes: int  # this plan and every running goal's
    week_minutes: int | None  # the hours a week for all goals; None until asked
    all_goals_over_minutes: int | None
    busy_minutes: int  # calendar busy time this week (from P3-11)


class GoalFitOut(BaseModel):
    fit: Fit
    week: WeekStats
