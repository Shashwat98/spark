from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
# "Hours a week for all goals" (D-094, D-101), in minutes: at most a whole week.
WeekMinutes = Annotated[int, Field(ge=0, le=7 * 24 * 60)]
Clock = Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
# Minutes left free between a goal's slot and what's around it (P3-13, D-113).
# The palette for goals and calendars (P3-14, D-114): tokens in design-system.md §1.
Colour = Literal["ochre", "malachite", "fig", "lotus"]
GapMinutes = Annotated[int, Field(ge=0, le=120)]


class FreeRange(BaseModel):
    """A daily stretch of time free for goals, "18:00" to "22:00" (end after start)."""

    model_config = ConfigDict(extra="forbid")

    start: Clock
    end: Clock

    @model_validator(mode="after")
    def _ordered(self) -> "FreeRange":
        if self.end <= self.start:
            raise ValueError("The end comes after the start.")
        return self


class FreeWindow(BaseModel):
    """The free window (D-098d, P3-11): when goals can have time, weekdays and weekends.
    With it set, this week's hours for all goals are the window minus calendar busy time."""

    model_config = ConfigDict(extra="forbid")

    weekdays: FreeRange | None = None
    weekends: FreeRange | None = None


class SettingsOut(BaseModel):
    display_name: str
    goal_week_minutes: int | None  # None until it's been asked
    goal_free_window: FreeWindow | None  # None until it's set
    goal_gap_minutes: int  # 15 until it's changed
    calendar_colours: dict[str, Colour]  # by Google calendar id, those that have one


class SettingsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName | None = None
    goal_week_minutes: WeekMinutes | None = None
    # Sent as null to clear it; left out to keep it.
    goal_free_window: FreeWindow | None = None
    goal_gap_minutes: GapMinutes | None = None
    # Only the calendars named change; null takes a colour away.
    calendar_colours: dict[str, Colour | None] | None = None
