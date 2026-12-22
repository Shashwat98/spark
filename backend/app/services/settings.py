"""Server-side settings (DATA_MODEL `settings`; D-019, D-030). The display name used in
Today's greeting, and the hours a week for all goals (D-094, D-101). Per-device preferences
(theme) live on the device.
"""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Setting
from app.schemas.settings import SettingsOut, SettingsPatch

DEFAULT_DISPLAY_NAME = "Shash"
GOAL_WEEK_MINUTES = "goal_week_minutes"


async def goal_week_minutes(session: AsyncSession) -> int | None:
    """The typed hours a week for all goals, in minutes; None until it's been asked."""
    row = await session.get(Setting, GOAL_WEEK_MINUTES)
    value = row.value if row is not None else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


async def read(session: AsyncSession) -> SettingsOut:
    row = await session.get(Setting, "display_name")
    name = row.value if row is not None and isinstance(row.value, str) else DEFAULT_DISPLAY_NAME
    return SettingsOut(display_name=name, goal_week_minutes=await goal_week_minutes(session))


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
    await session.flush()
    return await read(session)
