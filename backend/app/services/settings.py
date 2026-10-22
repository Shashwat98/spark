"""Server-side settings (DATA_MODEL `settings`; D-019, D-030). Phase 1 exposes only the
display name used in Today's greeting. Per-device preferences (theme) live on the device.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Setting
from app.schemas.settings import SettingsOut, SettingsPatch

DEFAULT_DISPLAY_NAME = "Shash"


async def read(session: AsyncSession) -> SettingsOut:
    row = await session.get(Setting, "display_name")
    name = row.value if row is not None and isinstance(row.value, str) else DEFAULT_DISPLAY_NAME
    return SettingsOut(display_name=name)


async def update(session: AsyncSession, patch: SettingsPatch) -> SettingsOut:
    if patch.display_name is not None:
        row = await session.get(Setting, "display_name")
        if row is None:
            session.add(Setting(key="display_name", value=patch.display_name))
        else:
            row.value = patch.display_name
        await session.flush()
    return await read(session)
