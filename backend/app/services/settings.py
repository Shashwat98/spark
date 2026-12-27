"""Server-side settings (DATA_MODEL `settings`; D-019, D-030). The display name used in
Today's greeting, the hours a week for all goals (D-094, D-101), and the free window
for goals (D-098d, P3-11) with the gap around its slots (P3-13). Per-device preferences
(theme) live on the device.
"""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Setting
from app.schemas.settings import Colour, FreeWindow, SettingsOut, SettingsPatch

DEFAULT_DISPLAY_NAME = "Shash"
GOAL_WEEK_MINUTES = "goal_week_minutes"
GOAL_FREE_WINDOW = "goal_free_window"
GOAL_GAP_MINUTES = "goal_gap_minutes"
DEFAULT_GAP_MINUTES = 15  # the owner's choice (D-113)
CALENDAR_SEND_TASKS = "calendar_send_tasks"
CALENDAR_COLOURS = "calendar_colours"


async def goal_week_minutes(session: AsyncSession) -> int | None:
    """The typed hours a week for all goals, in minutes; None until it's been asked."""
    row = await session.get(Setting, GOAL_WEEK_MINUTES)
    value = row.value if row is not None else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


async def goal_free_window(session: AsyncSession) -> FreeWindow | None:
    """When goals can have time (D-098d); None until it's set."""
    row = await session.get(Setting, GOAL_FREE_WINDOW)
    if row is None or not isinstance(row.value, dict):
        return None
    window = FreeWindow.model_validate(row.value)
    return window if window.weekdays or window.weekends else None


async def goal_gap_minutes(session: AsyncSession) -> int:
    """Minutes left free around a goal's slot (P3-13); 15 until it's changed."""
    row = await session.get(Setting, GOAL_GAP_MINUTES)
    value = row.value if row is not None else None
    return value if isinstance(value, int) and not isinstance(value, bool) else DEFAULT_GAP_MINUTES


async def calendar_colours(session: AsyncSession) -> dict[str, Colour]:
    """The colours chosen for read calendars (P3-14), by calendar id."""
    row = await session.get(Setting, CALENDAR_COLOURS)
    value = row.value if row is not None else None
    return dict(value) if isinstance(value, dict) else {}


async def calendar_send_tasks(session: AsyncSession) -> bool:
    """Whether timed tasks go to the Spark calendar in Google (P3-12); on until switched off."""
    row = await session.get(Setting, CALENDAR_SEND_TASKS)
    return row is None or row.value is not False


async def set_calendar_send_tasks(session: AsyncSession, on: bool) -> None:
    await _put(session, CALENDAR_SEND_TASKS, on)
    await session.flush()


async def read(session: AsyncSession) -> SettingsOut:
    row = await session.get(Setting, "display_name")
    name = row.value if row is not None and isinstance(row.value, str) else DEFAULT_DISPLAY_NAME
    return SettingsOut(
        display_name=name,
        goal_week_minutes=await goal_week_minutes(session),
        goal_free_window=await goal_free_window(session),
        goal_gap_minutes=await goal_gap_minutes(session),
        calendar_colours=await calendar_colours(session),
    )


async def _put(session: AsyncSession, key: str, value: Any) -> None:
    row = await session.get(Setting, key)
    if row is None:
        session.add(Setting(key=key, value=value))
    else:
        row.value = value


async def update(session: AsyncSession, patch: SettingsPatch) -> SettingsOut:
    if patch.display_name is not None:
        await _put(session, "display_name", patch.display_name)
    if patch.goal_week_minutes is not None:
        await _put(session, GOAL_WEEK_MINUTES, patch.goal_week_minutes)
    if patch.goal_gap_minutes is not None:
        await _put(session, GOAL_GAP_MINUTES, patch.goal_gap_minutes)
    if patch.calendar_colours is not None:
        merged = {**await calendar_colours(session), **patch.calendar_colours}
        await _put(session, CALENDAR_COLOURS, {k: v for k, v in merged.items() if v is not None})
    if "goal_free_window" in patch.model_fields_set:
        window = patch.goal_free_window
        if window and (window.weekdays or window.weekends):
            await _put(session, GOAL_FREE_WINDOW, window.model_dump())
        elif (row := await session.get(Setting, GOAL_FREE_WINDOW)) is not None:
            await session.delete(row)  # cleared: back to the typed hours
    await session.flush()
    return await read(session)
