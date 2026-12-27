"""One-day changes against the real Google (P3-14, D-114), on a THROWAWAY database.

Set up and run like `calendar_write_check.py`, whose `Check` it uses: the same guard (writes to
the Spark calendar only) and the same tidying up, also when a step fails.
"""

import asyncio
import sys
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from calendar_write_check import Check, check, failures
from sqlalchemy import func, make_url, select

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.models import CalendarSync, Task

TODAY = datetime.now().astimezone().date()
DAYS = [TODAY + timedelta(days=n) for n in range(1, 9)]  # tomorrow on; the task is daily


def change(day: date | None, at: str | None = None, minutes: int | None = None) -> dict[str, Any]:
    return {
        "skip": day is None,
        "day": day.isoformat() if day else None,
        "start_time": at,
        "est_minutes": minutes,
    }


async def shown(c: Check, event: dict[str, Any]) -> dict[str, str]:
    """The next days' instances in Google: original day → "day HH:MM minutes"."""
    out = {}
    # Bounded, or the changed days are on a later page: Google lists them last.
    until = datetime.combine(DAYS[-1] + timedelta(days=2), time()).astimezone()
    params = {"timeMax": until.isoformat()}
    path = f"/{event['id']}/instances"
    for item in (await c.google("GET", path, params=params))["items"]:
        original = datetime.fromisoformat(item["originalStartTime"]["dateTime"]).astimezone()
        start = datetime.fromisoformat(item["start"]["dateTime"]).astimezone()
        end = datetime.fromisoformat(item["end"]["dateTime"]).astimezone()
        length = round((end - start).total_seconds() / 60)
        if original.date() <= DAYS[-1]:
            out[original.date().isoformat()] = f"{start:%Y-%m-%d %H:%M} {length}"
    return out


def text(day: date, at: str = "18:00", minutes: int = 45) -> str:
    return f"{day.isoformat()} {at} {minutes}"


async def steps(c: Check) -> None:
    d = [x.isoformat() for x in DAYS]
    task_id = await c.add(
        "days", starts_on=TODAY, rrule="FREQ=DAILY", start_time=time(18), est_minutes=45
    )
    moved = {d[0]: change(DAYS[1], "07:30", 20), d[2]: change(None)}
    await c.edit(task_id, exceptions=moved)
    await c.sync()
    (event,) = await c.events(task_id)
    got = await shown(c, event)
    check("a new series goes with its moved day", got.get(d[0]) == text(DAYS[1], "07:30", 20), got)
    check("and without its skipped day", d[2] not in got)
    check("the others are as usual", got.get(d[1]) == text(DAYS[1]))
    await c.quiet("sent")

    await c.edit(task_id, exceptions=None)
    await c.sync()
    got = await shown(c, event)
    check("put back: the moved day", got.get(d[0]) == text(DAYS[0]), got)
    check("put back: the skipped day", got.get(d[2]) == text(DAYS[2]))
    await c.quiet("put back")

    await c.edit(task_id, exceptions=moved)
    await c.sync()
    await c.edit(task_id, start_time=time(19))
    await c.sync()
    got = await shown(c, event)
    check("every week moved: the others follow", got.get(d[1]) == text(DAYS[1], "19:00"), got)
    check("every week moved: the changed day stays", got.get(d[0]) == text(DAYS[1], "07:30", 20))
    check("every week moved: the skipped day stays skipped", d[2] not in got)
    await c.quiet("every week moved")

    items = {
        datetime.fromisoformat(i["originalStartTime"]["dateTime"]).astimezone().date(): i
        for i in await c.instances(event)
    }
    start = datetime.combine(DAYS[4], time(9)).astimezone()
    body = {
        "start": {"dateTime": start.isoformat()},
        "end": {"dateTime": (start + timedelta(minutes=30)).isoformat()},
    }
    await c.google("PATCH", f"/{items[DAYS[3]]['id']}", json=body)
    await c.google("DELETE", f"/{items[DAYS[5]]['id']}")
    counts = await c.sync()
    task = await c.task(task_id)
    want = moved | {d[3]: change(DAYS[4], "09:00", 30), d[5]: change(None)}
    check("one day moved and one deleted in Google come back", task.exceptions == want, counts)
    check("the task itself is as it was", task.start_time == time(19) and bool(task.rrule))
    await c.quiet("changed in Google")

    async with get_sessionmaker()() as s, s.begin():
        for row in await s.scalars(select(CalendarSync).where(CalendarSync.is_spark)):
            row.sync_token = None  # a full read
    await c.sync()
    check("a full read keeps them", (await c.task(task_id)).exceptions == want)

    start = datetime.combine(TODAY, time(20)).astimezone()
    body = {
        "start": {"dateTime": start.isoformat(), "timeZone": event["start"]["timeZone"]},
        "end": {
            "dateTime": (start + timedelta(minutes=45)).isoformat(),
            "timeZone": event["start"]["timeZone"],
        },
    }
    await c.google("PATCH", f"/{event['id']}", json=body)
    await c.sync()
    task = await c.task(task_id)
    check("the series moved in Google moves the task", task.start_time == time(20))
    got = await shown(c, event)
    # Google forgets every one-day change when the series' time changes there; so does Spark.
    check(
        "Google put every day back as usual",
        got == {k: text(date.fromisoformat(k), "20:00") for k in [TODAY.isoformat(), *d]},
        got,
    )
    check("and Spark's days match", task.exceptions is None, task.exceptions)
    await c.quiet("the series moved in Google")


async def main() -> None:
    name = make_url(get_settings().database_url).database or ""
    assert name.endswith("_e2e"), "Only on a throwaway database."
    async with get_sessionmaker()() as s:
        assert not await s.scalar(select(func.count()).select_from(Task))
        spark = (await s.scalars(select(CalendarSync).where(CalendarSync.is_spark))).one()
    c = Check(spark.calendar_id)
    print(f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC")
    try:
        await steps(c)
    finally:
        await c.tidy()
        await c.http.aclose()
        await get_engine().dispose()
    print("FAILED: " + ", ".join(failures) if failures else "All as expected.")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    asyncio.run(main())
