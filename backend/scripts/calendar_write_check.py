"""Calendar write against the real Google (P3-12, D-112), on a THROWAWAY database.

    $env:DATABASE_URL = "...spark_e2e"      # with google_auth and calendar_sync copied in
    uv run python -u scripts/calendar_write_check.py

Makes its own tasks ("Spark check …"), and plays both sides: Spark through `calendar_read.sync`,
and the person in Google through the API. Every step says what it expected. It writes to the
Spark calendar only (any other write stops it), and deletes every event it wrote at the end,
also when a step fails. Refuses to run unless the database name ends in `_e2e` and has no
tasks of its own.
"""

import asyncio
import sys
import uuid
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

import httpx
from dateutil.tz import tzlocal
from sqlalchemy import func, make_url, select

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.models import CalendarSync, Task
from app.services import calendar_read
from app.services import google_calendar as google

failures: list[str] = []


def check(what: str, ok: bool, detail: object = "") -> None:
    print(f"{'ok  ' if ok else 'FAIL'} {what}" + (f"  ({detail})" if detail != "" else ""))
    if not ok:
        failures.append(what)


class Check:
    def __init__(self, calendar_id: str) -> None:
        self.path = f"/calendars/{quote(calendar_id, safe='')}/events"
        self.tasks: list[uuid.UUID] = []
        self.http = httpx.AsyncClient(timeout=20, event_hooks={"request": [self.only_spark]})

    async def only_spark(self, request: httpx.Request) -> None:
        url = str(request.url)
        if request.method != "GET" and url != google.TOKEN_URL:
            if not url.startswith(f"{google.API}{self.path}"):
                raise SystemExit("Stopped: a write that isn't to the Spark calendar.")

    async def google(self, method: str, path: str = "", **kwargs: Any) -> dict[str, Any]:
        async with get_sessionmaker()() as s:
            out = await google.call(s, self.http, method, self.path + path, **kwargs)
            await s.commit()
            return out

    async def sync(self) -> dict[str, int]:
        async with get_sessionmaker()() as s:
            counts = await calendar_read.sync(s, self.http)
            await s.commit()
            assert counts is not None
            return counts

    async def quiet(self, what: str) -> None:
        for _ in range(2):
            c = await self.sync()
        check(f"{what}: then nothing more to do", c["sent"] == 0 and c["tasks"] == 0, c)

    async def add(self, title: str, **fields: Any) -> uuid.UUID:
        now = datetime.now(UTC)
        task = Task(
            id=uuid.uuid4(), created_at=now, updated_at=now, origin_device="check",
            title=f"Spark check {title}", notes="SECRET notes", status="open", **fields,
        )  # fmt: skip
        self.tasks.append(task.id)
        async with get_sessionmaker()() as s, s.begin():
            s.add(task)
        return task.id

    async def edit(self, task_id: uuid.UUID, **fields: Any) -> None:
        async with get_sessionmaker()() as s, s.begin():
            task = await s.get(Task, task_id)
            assert task is not None
            for key, value in fields.items():
                setattr(task, key, value)
            task.updated_at = datetime.now(UTC)

    async def task(self, task_id: uuid.UUID) -> Task:
        async with get_sessionmaker()() as s:
            task = await s.get(Task, task_id)
            assert task is not None
            return task

    async def events(self, task_id: uuid.UUID) -> list[dict[str, Any]]:
        params = {"privateExtendedProperty": f"spark_task_id={task_id}"}
        items = (await self.google("GET", params=params)).get("items", [])
        return [e for e in items if e["status"] != "cancelled" and "recurringEventId" not in e]

    async def instances(self, event: dict[str, Any], ahead: bool = False) -> list[dict[str, Any]]:
        params = {"timeMin": datetime.now(UTC).isoformat()} if ahead else {}
        return list((await self.google("GET", f"/{event['id']}/instances", params=params))["items"])

    async def tidy(self) -> None:
        left = 0
        for task_id in self.tasks:
            for event in await self.events(task_id):
                await self.google("DELETE", f"/{event['id']}", missing_ok=True)
            left += len(await self.events(task_id))
        check("everything the check wrote is deleted", left == 0, left)


def at(day: date, hour: int, minute: int = 0) -> dict[str, str]:
    return {"dateTime": datetime.combine(day, time(hour, minute), tzlocal()).isoformat()}


def starts(event: dict[str, Any]) -> str:
    """Its start in the laptop's zone (Google answers in the calendar's, which is UTC)."""
    return (
        datetime.fromisoformat(event["start"]["dateTime"]).astimezone(tzlocal()).strftime("%H:%M")
    )


async def run(c: Check) -> None:
    today = datetime.now().date()
    soon = today + timedelta(days=2)

    once = await c.add("once", due_date=soon, start_time=time(6, 10))
    counts = await c.sync()
    (event,) = await c.events(once)
    check("a timed task becomes an event", counts["sent"] == 1, event["start"])
    check("nothing private is on it", "SECRET" not in str(event) and "description" not in event)
    await c.quiet("created")

    await c.google("PATCH", f"/{event['id']}", json={
        "summary": "Spark check moved",
        "start": at(soon, 7, 30), "end": at(soon, 8, 15)})  # fmt: skip
    await c.sync()
    t = await c.task(once)
    check("moved in Google, it moves in Spark",
          (t.title, t.start_time, t.est_minutes) == ("Spark check moved", time(7, 30), 45),
          (t.title, t.start_time, t.est_minutes))  # fmt: skip
    await c.quiet("moved in Google")

    await c.edit(once, start_time=time(9, 0))
    await c.sync()
    (event,) = await c.events(once)
    check("moved in Spark, it moves in Google", starts(event) == "09:00", starts(event))
    await c.quiet("moved in Spark")

    await c.edit(once, calendar=None, start_time=time(9, 30))  # a link that was never saved
    await c.sync()
    found = await c.events(once)
    check("a lost link makes no duplicate", [starts(e) for e in found] == ["09:30"], len(found))
    await c.quiet("lost link")

    await c.google("PATCH", f"/{event['id']}", json={
        "start": {"date": soon.isoformat(), "dateTime": None, "timeZone": None},
        "end": {"date": (soon + timedelta(days=1)).isoformat(), "dateTime": None,
                "timeZone": None}})  # fmt: skip
    await c.edit(once, start_time=time(10, 0))  # later in Spark: Spark wins
    await c.sync()
    (event,) = await c.events(once)
    check("all-day in Google, then timed in Spark", starts(event) == "10:00", starts(event))
    await c.quiet("timed again")

    await c.edit(once, due_date=None, starts_on=soon, rrule="FREQ=DAILY")
    await c.sync()
    (event,) = await c.events(once)
    check("it starts repeating", bool(event.get("recurrence")), event.get("recurrence"))
    await c.edit(once, due_date=soon, starts_on=None, rrule=None)
    await c.sync()
    (event,) = await c.events(once)
    check("it stops repeating", not event.get("recurrence"), event.get("recurrence"))
    await c.quiet("repeat on and off")

    await c.edit(once, status="done")
    await c.sync()
    check("done takes its future event away", await c.events(once) == [])
    await c.quiet("done")

    # ---- a series that began last week
    began = today - timedelta(days=7)
    days = ",".join(sorted({"MO TU WE TH FR SA SU".split()[(today.weekday() + n) % 7]
                            for n in (0, 2)}))  # fmt: skip
    series = await c.add("series", starts_on=began, rrule=f"FREQ=WEEKLY;BYDAY={days}",
                         start_time=time(5, 0), est_minutes=20)  # fmt: skip
    await c.sync()
    (event,) = await c.events(series)
    check("a repeating task is one series", bool(event.get("recurrence")), event["recurrence"])
    await c.quiet("series created")

    instances = await c.instances(event, ahead=True)
    first, second = instances[1], instances[2]
    await c.google("DELETE", f"/{first['id']}")
    day = datetime.fromisoformat(second["start"]["dateTime"]).date()
    await c.google("PATCH", f"/{second['id']}", json={"start": at(day, 21), "end": at(day, 21, 20)})
    before = await c.task(series)
    counts = await c.sync()
    after = await c.task(series)
    check("one occurrence comes back, the series as it was (more in calendar_days_check.py)",
          len(after.exceptions or {}) == 2 and after.start_time == before.start_time
          and counts["sent"] == 0, counts)  # fmt: skip
    await c.quiet("one occurrence")

    await c.google("PATCH", f"/{event['id']}", json={
        "start": at(began, 6) | {"timeZone": event["start"]["timeZone"]},
        "end": at(began, 6, 30) | {"timeZone": event["start"]["timeZone"]},
        "recurrence": ["RRULE:FREQ=WEEKLY;WKST=SU;BYDAY=" + ",".join(reversed(days.split(",")))],
    })  # fmt: skip
    await c.sync()
    t = await c.task(series)
    check("the series moved in Google", (t.start_time, t.est_minutes) == (time(6, 0), 30),
          (t.start_time, t.est_minutes, t.rrule, t.starts_on))  # fmt: skip
    await c.quiet("series moved")

    await c.edit(series, status="archived")
    await c.sync()
    (event,) = await c.events(series)
    ahead, past = await c.instances(event, ahead=True), await c.instances(event)
    check("paused, it ends now and its past stays", not ahead and bool(past), event["recurrence"])
    await c.quiet("paused")

    await c.edit(series, status="open")
    await c.sync()
    (event,) = await c.events(series)
    check("open again, it's back", "UNTIL" not in str(event["recurrence"]), event["recurrence"])
    await c.quiet("open again")

    await c.google("DELETE", f"/{event['id']}")
    await c.sync()
    t = await c.task(series)
    check("deleted in Google, it's unscheduled, not deleted",
          t.start_time is None and t.status == "open" and t.deleted_at is None)  # fmt: skip
    await c.quiet("deleted in Google")


async def main() -> None:
    if not (make_url(get_settings().database_url).database or "").endswith("_e2e"):
        raise SystemExit("Refusing: this check runs on a database ending in _e2e only.")
    async with get_sessionmaker()() as s:
        spark = await s.scalar(select(CalendarSync).where(CalendarSync.is_spark))
        if spark is None or await s.scalar(select(func.count()).select_from(Task)):
            raise SystemExit("Needs the Spark calendar's row, and no tasks.")
    c = Check(spark.calendar_id)
    try:
        await run(c)
    finally:
        await c.tidy()
        await c.http.aclose()
        await get_engine().dispose()
    print(f"\n{len(failures)} failed" if failures else "\nall passed")
    raise SystemExit(bool(failures))


if __name__ == "__main__":
    asyncio.run(main())
