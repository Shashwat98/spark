"""Settings (P1-13): the display name in the greeting (D-030) and the hours a week for all
goals (D-094, D-101)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.settings import SettingsOut, SettingsPatch
from app.services import settings as service

Session = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("")
async def read_settings(session: Session) -> SettingsOut:
    return await service.read(session)


@router.patch("")
async def update_settings(patch: SettingsPatch, session: Session) -> SettingsOut:
    result = await service.update(session, patch)
    await session.commit()
    return result
