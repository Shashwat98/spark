"""The nightly export (P1-18), run by APScheduler inside the API process.

A laptop is often asleep at 03:00, so instead of one fixed run there's a check every
15 minutes (and shortly after start): if no export has finished since the most recent
03:00 laptop time, export now. That's once a day, at the first chance after 3 am. Any
export counts, including one from Settings.
"""

import logging
from datetime import datetime, time, timedelta
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import Settings, get_settings
from app.db import get_sessionmaker
from app.export.dump import DumpTarget
from app.export.service import read_last, run_export

log = logging.getLogger(__name__)

NIGHTLY_AT = time(3, 0)
CHECK_EVERY = timedelta(minutes=15)
FIRST_CHECK_AFTER = timedelta(minutes=2)


def dump_target(settings: Settings) -> DumpTarget:
    return DumpTarget(
        database_url=settings.database_url,
        container=settings.pg_dump_container,
        docker=settings.docker_bin,
    )


def is_due(last: datetime | None, now: datetime) -> bool:
    """True if no export has finished since the most recent NIGHTLY_AT before `now`.

    `now` is aware, in the laptop's time zone.
    """
    if last is None:
        return True
    cutoff = now.replace(hour=NIGHTLY_AT.hour, minute=NIGHTLY_AT.minute, second=0, microsecond=0)
    if now < cutoff:
        cutoff -= timedelta(days=1)
    return last < cutoff


async def export_if_due() -> None:
    settings = get_settings()
    last = read_last(settings.export_dir)
    if not is_due(last.exported_at if last else None, datetime.now().astimezone()):
        return
    try:
        async with get_sessionmaker()() as session:
            result = await run_export(
                session,
                settings.export_dir,
                trigger="nightly",
                dump=dump_target(settings),
                files=settings.data_dir,
            )
        log.info("Nightly export written to %s", result.folder)
    except Exception:  # a failed night must not stop the scheduler; it retries in 15 min
        log.exception("Nightly export failed")


def start_scheduler(settings: Settings) -> Any:
    """Start the nightly export, or return None when it's switched off or not set up."""
    if not settings.nightly_export or settings.export_dir is None:
        return None
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        export_if_due,
        "interval",
        seconds=CHECK_EVERY.total_seconds(),
        next_run_time=datetime.now().astimezone() + FIRST_CHECK_AFTER,
        id="nightly-export",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    return scheduler
