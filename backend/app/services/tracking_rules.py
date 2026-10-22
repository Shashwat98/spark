"""Validation rules for trackers and metrics, shared by the REST API and sync (P1-08).

Pure functions: they take plain values and return the normalised version, or raise
Invalid with a message the app can show.
"""

from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PositiveFloat,
    PositiveInt,
    StringConstraints,
    ValidationError,
    field_validator,
)

from app.models.tracking import CADENCES, METRIC_TYPES
from app.services.errors import Invalid

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]

# ---------------------------------------------------------------- cadence (D-025)


def check_cadence(cadence: str, cadence_days: list[int] | None) -> list[int] | None:
    """Return cadence_days normalised (sorted, unique), or raise Invalid."""
    if cadence not in CADENCES:
        raise Invalid(f"Cadence must be one of: {', '.join(CADENCES)}.")
    if cadence in ("daily", "whenever"):
        if cadence_days:
            raise Invalid(f"A {cadence} tracker doesn't take days.")
        return None
    days = sorted(set(cadence_days or []))
    if any(d < 1 or d > 7 for d in days):
        raise Invalid("Days are ISO weekdays: 1 (Monday) to 7 (Sunday).")
    if cadence == "weekly" and len(days) != 1:
        raise Invalid("A weekly tracker needs exactly one day.")
    if cadence == "days" and not days:
        raise Invalid("Pick at least one day.")
    return days


# ---------------------------------------------------------------- metric options (D-027)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NumberOptions(_Strict):
    step: PositiveFloat | None = None


class DurationOptions(_Strict):
    quick_minutes: list[PositiveInt] | None = Field(default=None, min_length=1, max_length=6)


class ScaleOptions(_Strict):
    # Scale is always 1–5, drawn as moon phases (D-021); only the ends can be labelled.
    labels: dict[Literal["1", "5"], Label] | None = None


class ChoiceOptions(_Strict):
    choices: list[Label] = Field(min_length=2, max_length=6)

    @field_validator("choices")
    @classmethod
    def _unique(cls, value: list[str]) -> list[str]:
        if len({v.casefold() for v in value}) != len(value):
            raise ValueError("choices must be different from each other")
        return value


class Target(_Strict):
    """Never shown as pass/fail; history draws it as a dashed reference line."""

    value: float = Field(gt=0)  # in the metric's stored unit (seconds for durations)
    per: Literal["day", "week"]
    direction: Literal["at_least", "at_most"] = "at_least"


_OPTIONS: dict[str, type[_Strict] | None] = {
    "number": NumberOptions,
    "duration": DurationOptions,
    "scale": ScaleOptions,
    "choice": ChoiceOptions,
    "boolean": None,
    "text": None,
}
_TAKES_TARGET = {"number", "duration"}  # SCREENS.md §7.3
_TAKES_UNIT = {"number"}  # durations are always stored in seconds


def _first_error(exc: ValidationError) -> str:
    err = exc.errors()[0]
    where = ".".join(str(p) for p in err["loc"])
    return f"{where}: {err['msg']}" if where else str(err["msg"])


def check_metric_config(
    metric_type: str,
    unit: str | None,
    options: dict[str, Any] | None,
    target: dict[str, Any] | None,
) -> tuple[str | None, dict[str, Any] | None, dict[str, Any] | None]:
    """Return (unit, options, target) normalised for this metric type, or raise Invalid."""
    if metric_type not in METRIC_TYPES:
        raise Invalid(f"Metric type must be one of: {', '.join(METRIC_TYPES)}.")

    if unit is not None and metric_type not in _TAKES_UNIT:
        raise Invalid(f"A {metric_type} metric doesn't take a unit.")

    model = _OPTIONS[metric_type]
    if model is None:
        if options:
            raise Invalid(f"A {metric_type} metric doesn't take options.")
        clean_options = None
    elif options is None and metric_type == "choice":
        raise Invalid("A choice metric needs 2 to 6 choices.")
    elif options is None:
        clean_options = None
    else:
        try:
            clean_options = model.model_validate(options).model_dump(exclude_none=True) or None
        except ValidationError as exc:
            raise Invalid(f"Options for a {metric_type} metric: {_first_error(exc)}") from exc

    if target is None:
        clean_target = None
    elif metric_type not in _TAKES_TARGET:
        raise Invalid(f"A {metric_type} metric doesn't take a target.")
    else:
        try:
            clean_target = Target.model_validate(target).model_dump()
        except ValidationError as exc:
            raise Invalid(f"Target: {_first_error(exc)}") from exc

    return unit, clean_options, clean_target
