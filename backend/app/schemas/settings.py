from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
# "Hours a week for all goals" (D-094, D-101), in minutes: at most a whole week.
WeekMinutes = Annotated[int, Field(ge=0, le=7 * 24 * 60)]


class SettingsOut(BaseModel):
    display_name: str
    goal_week_minutes: int | None  # None until it's been asked


class SettingsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName | None = None
    goal_week_minutes: WeekMinutes | None = None
