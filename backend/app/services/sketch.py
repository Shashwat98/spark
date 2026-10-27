"""Spark's tracker sketch (P2-22, SCREENS §7.1–7.2, D-088): a structure from a sentence.

The model answers in a flat, model-friendly shape (`Drafted`): areas → trackers →
metrics, with plain fields for each metric's settings ("unit", "low"/"high" words for a
scale, "choices", an "aim"). It's checked with the same rules as a tracker or metric made
by hand (`tracking_rules`), within limits (at most 6 trackers, 1–4 metrics each), and
turned into the stored shape (`SketchArea` …: cadence days, options and targets as the
tables hold them; durations in seconds). Areas whose names match existing ones are reused.

Nothing is written here: the sketch lives in the job's result and on the device until the
person keeps it (the device creates the rows, D-088).
"""

import uuid
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.schemas.sketch import Sketch, SketchArea, SketchMetric, SketchTracker
from app.services.errors import Invalid
from app.services.tracking_rules import check_cadence, check_metric_config

MAX_TRACKERS = 6
MAX_METRICS = 4

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
MetricKind = Literal["number", "duration", "scale", "boolean", "choice", "text"]


# ---------------------------------------------------------------- what the model writes


class DraftedMetric(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    type: MetricKind
    unit: str | None = None  # number only: "h", "km", "pages"
    low: str | None = None  # scale only: the word for 1
    high: str | None = None  # scale only: the word for 5
    choices: list[str] | None = None  # choice only: 2–6 options
    aim: float | None = None  # number (its unit) or duration (minutes)
    aim_per: Literal["day", "week"] | None = None


class DraftedTracker(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    cadence: Literal["daily", "weekly", "days", "whenever"]
    days: list[int]  # ISO weekdays: one for weekly, some for days, none otherwise
    metrics: Annotated[list[DraftedMetric], Field(min_length=1, max_length=MAX_METRICS)]


class DraftedArea(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    trackers: Annotated[list[DraftedTracker], Field(min_length=1)]


class Drafted(BaseModel):
    """The model's sketch, checked with the same rules as a hand-made tracker."""

    model_config = ConfigDict(extra="forbid")

    areas: Annotated[list[DraftedArea], Field(min_length=1)]

    @model_validator(mode="after")
    def _fits(self) -> "Drafted":
        trackers = [t for a in self.areas for t in a.trackers]
        if len(trackers) > MAX_TRACKERS:
            raise ValueError(f"at most {MAX_TRACKERS} trackers in all, not {len(trackers)}")
        if len({a.name.casefold() for a in self.areas}) != len(self.areas):
            raise ValueError("each area appears once")
        for tracker in trackers:
            names = [m.name.casefold() for m in tracker.metrics]
            if len(set(names)) != len(names):
                raise ValueError(f"{tracker.name}: each metric needs its own name")
            try:
                stored_tracker(tracker)
            except Invalid as exc:
                raise ValueError(f"{tracker.name}: {exc.detail}") from exc
        return self


# ---------------------------------------------------------------- the stored shape


def stored_metric(m: DraftedMetric) -> SketchMetric:
    options: dict[str, Any] | None = None
    if m.type == "scale" and (m.low or m.high):
        options = {
            "labels": {k: v.strip() for k, v in (("1", m.low), ("5", m.high)) if v and v.strip()}
        }
    if m.type == "choice":
        options = {"choices": [c.strip() for c in m.choices or [] if c.strip()]}
    target = None
    if m.aim is not None and m.type in ("number", "duration"):
        value = m.aim * 60 if m.type == "duration" else m.aim
        target = {"value": value, "per": m.aim_per or "day", "direction": "at_least"}
    unit = (m.unit or "").strip() or None if m.type == "number" else None
    unit, options, target = check_metric_config(m.type, unit, options, target)
    return SketchMetric(name=m.name, type=m.type, unit=unit, options=options, target=target)


def stored_tracker(t: DraftedTracker) -> SketchTracker:
    days = check_cadence(t.cadence, t.days or None)
    return SketchTracker(
        name=t.name,
        cadence=t.cadence,
        cadence_days=days,
        metrics=[stored_metric(m) for m in t.metrics],
    )


def stored(drafted: Drafted, existing: dict[str, uuid.UUID]) -> Sketch:
    """The sketch as the tables hold it; `existing` maps area names (casefolded) to ids."""
    return Sketch(
        areas=[
            SketchArea(
                name=a.name,
                area_id=existing.get(a.name.casefold()),
                trackers=[stored_tracker(t) for t in a.trackers],
            )
            for a in drafted.areas
        ]
    )
