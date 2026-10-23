"""Export and backup (P1-18, D-031): Settings' "Export everything" and its status."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.export.schedule import dump_target
from app.export.service import read_last, run_export
from app.schemas.export import ExportOut, ExportStatus

Session = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/export", tags=["export"])


@router.get("")
async def export_status() -> ExportStatus:
    """Where exports go, and the last one (manual or nightly)."""
    folder = get_settings().export_dir
    return ExportStatus(folder=str(folder) if folder else None, last=read_last(folder))


@router.post("")
async def export_everything(session: Session) -> ExportOut:
    """Write Markdown, CSV, JSON and a database backup to EXPORT_DIR. Takes a few seconds;
    no LLM is involved. A failed backup is reported in `dump_error`, not as an error."""
    settings = get_settings()
    return await run_export(
        session,
        settings.export_dir,
        trigger="manual",
        dump=dump_target(settings),
        files=settings.data_dir,
    )
