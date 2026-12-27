"""Calendar sync (P3-11, P3-12, D-097, D-098i): Google's events into `calendar_events`,
and the Spark calendar both ways.

The laptop's worker calls `sync` every 10 minutes while Google is connected, and Settings'
**Sync now** calls it too (`POST /calendar/sync`). Only calendars chosen to read are read,
and Spark's own: its tasks' events go to `calendar_write.settle` (they show as tasks, so
they're never rows here), anything else added there is an event like any other. When every
calendar is read, `calendar_write.send` brings Google up to date with the tasks.

- **Full read:** the events from 7 days back to 8 weeks ahead, in the laptop's time zone,
  recurring events expanded (`singleEvents`). Rows the read didn't see are tombstoned.
  A calendar gets a full read the first time, when Google says its sync token is too old
  (410), and once a day, so the 8-week window moves on with the days.
- **Incremental read:** only what changed since the last read (`syncToken`). A cancelled
  event (or a whole cancelled series) is tombstoned; an event moved out of the window too.
- Each occurrence is one row, found again by its Google id. A new row's id is the uuid5 of
  (calendar, event, original start), so a crash between reading and saving can't add a
  second row for the same occurrence.

Nothing is sent to Google from here but the calendar id and these read parameters.
"""

import logging
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from typing import Any
from urllib.parse import quote

import httpx
from dateutil.tz import tzlocal
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CalendarEvent, CalendarSync, GoogleAuth
from app.models.calendar import calendar_event_id
from app.services import calendar_write, settings
from app.services import google_calendar as google

log = logging.getLogger(__name__)

DAYS_BACK = 7
DAYS_AHEAD = 56  # 8 weeks
EVERY = timedelta(minutes=10)
LAPTOP = "laptop"
UNTITLED = "Busy"  # an event with no title (or one the account can only see as busy)
LOCK_SQL = "hashtext('spark.calendar')"

Item = dict[str, Any]


def window(now: datetime, tz: tzinfo) -> tuple[datetime, datetime]:
    """From local midnight 7 days back to the end of the day 8 weeks ahead."""
    today = now.astimezone(tz).date()
    start = datetime.combine(today - timedelta(days=DAYS_BACK), time(), tz)
    end = datetime.combine(today + timedelta(days=DAYS_AHEAD + 1), time(), tz)
    return start, end


async def connected(session: AsyncSession) -> bool:
    row = await session.get(GoogleAuth, 1)
    return row is not None and row.state == "connected"


async def sync(
    session: AsyncSession,
    http: httpx.AsyncClient,
    *,
    now: datetime | None = None,
    tz: tzinfo | None = None,
) -> dict[str, int] | None:
    """Read every calendar chosen to read and Spark's own, then send the tasks. Returns
    counts, or None when another sync is running. Raises NotConnected, NeedsReconnect or
    Unreachable like `google.call`; the caller commits either way (the problem is
    kept for Settings)."""
    now = now or datetime.now(UTC)
    tz = tz or tzlocal()
    if not await session.scalar(text(f"SELECT pg_try_advisory_xact_lock({LOCK_SQL})")):
        return None
    if not await connected(session):
        # Not connected, or waiting for Reconnect: leave everything as it was.
        await google.access_token(session, http)  # raises the right one
    rows = list(await session.scalars(select(CalendarSync)))
    today = now.astimezone(tz).date()
    if not any(r.is_spark for r in rows) or any(
        (r.read or r.is_spark) and _full_due(r, today, tz) for r in rows
    ):
        await google.refresh_calendars(session, http)  # once a day: calendars gone or renamed
        rows = list(await session.scalars(select(CalendarSync)))
    reading = [r for r in rows if r.read or r.is_spark]
    counts = {"calendars": len(reading), "changed": 0, "removed": 0, "tasks": 0, "sent": 0}
    counts["removed"] += await _forget_unread(session, {r.calendar_id for r in reading})
    for row in [r for r in rows if not r.read and not r.is_spark and r.sync_token]:
        row.sync_token = None
    for row in reading:
        try:
            await _sync_one(session, http, row, now, tz, counts)
        except google.NotFound:
            if not row.is_spark:
                raise
            # The Spark calendar was deleted in Google: make it again, and send the tasks there.
            # Their links name the old calendar, so nothing is taken for unscheduled.
            await google.refresh_calendars(session, http)
            row = await _spark(session)
            await _sync_one(session, http, row, now, tz, counts)
    await session.flush()
    counts["sent"] = await calendar_write.send(
        session,
        http,
        (await _spark(session)).calendar_id,
        on=await settings.calendar_send_tasks(session),
        now=now,
        tz=tz,
    )
    return counts


async def _spark(session: AsyncSession) -> CalendarSync:
    return (await session.scalars(select(CalendarSync).where(CalendarSync.is_spark))).one()


def _full_due(row: CalendarSync, today: date, tz: tzinfo) -> bool:
    if row.sync_token is None or row.last_synced_at is None:
        return True
    return row.last_synced_at.astimezone(tz).date() < today


async def _sync_one(
    session: AsyncSession,
    http: httpx.AsyncClient,
    row: CalendarSync,
    now: datetime,
    tz: tzinfo,
    counts: dict[str, int],
) -> None:
    start, end = window(now, tz)
    full = _full_due(row, now.astimezone(tz).date(), tz)
    try:
        items, token = await _read(session, http, row, start, end, full=full)
    except google.Gone:
        full = True
        items, token = await _read(session, http, row, start, end, full=True)
    if row.is_spark:
        items, tasks = await calendar_write.settle(
            session, http, row.calendar_id, items, full=full, now=now, tz=tz
        )
        counts["tasks"] += tasks
    known = {
        e.event_id: e
        for e in await session.scalars(
            select(CalendarEvent).where(CalendarEvent.calendar_id == row.calendar_id)
        )
    }
    changed = removed = 0
    seen: set[str] = set()
    for item in items:
        if item.get("status") == "cancelled":
            removed += _cancel(known, item["id"], now)
            continue
        event = _parse(item)
        if event is None:
            continue
        if not _within(event, start, end):
            removed += _cancel(known, item["id"], now, exact=True)
            continue
        seen.add(item["id"])
        changed += _upsert(session, known, row.calendar_id, item, event, now)
    if full:  # anything the full read didn't see is gone
        for event_id, existing in known.items():
            if event_id not in seen and existing.deleted_at is None:
                existing.deleted_at = existing.updated_at = now
                removed += 1
    row.sync_token = token
    row.last_synced_at = now
    row.last_error = None
    counts["changed"] += changed
    counts["removed"] += removed


async def _read(
    session: AsyncSession,
    http: httpx.AsyncClient,
    row: CalendarSync,
    start: datetime,
    end: datetime,
    *,
    full: bool,
) -> tuple[list[Item], str | None]:
    """Every page of a full or incremental read, and the next sync token."""
    path = f"/calendars/{quote(row.calendar_id, safe='')}/events"
    base: dict[str, str] = {"singleEvents": "true", "maxResults": "2500"}
    if full or not row.sync_token:
        base |= {"timeMin": start.isoformat(), "timeMax": end.isoformat()}
        if row.is_spark:
            base |= {"showDeleted": "true"}  # one occurrence skipped in Google (D-114)
    else:
        base |= {"syncToken": row.sync_token}
    items: list[Item] = []
    page: str | None = None
    while True:
        params = base | ({"pageToken": page} if page else {})
        data = await google.call(session, http, "GET", path, params=params)
        items += data.get("items", [])
        page = data.get("nextPageToken")
        if not page:
            return items, data.get("nextSyncToken")


def _parse(item: Item) -> dict[str, Any] | None:
    """A Google event as a row's fields, or None if it can't be placed in time."""
    start, end = item.get("start") or {}, item.get("end") or {}
    fields: dict[str, Any] = {
        "title": (item.get("summary") or "").strip() or UNTITLED,
        "busy": item.get("transparency") != "transparent",
        "spark_task_id": calendar_write.task_id_of(item),
    }
    try:
        if "dateTime" in start and "dateTime" in end:
            starts_at = datetime.fromisoformat(start["dateTime"])
            ends_at = datetime.fromisoformat(end["dateTime"])
            if starts_at.tzinfo is None or ends_at < starts_at:
                return None
            return fields | {
                "all_day": False,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "start_date": None,
                "end_date": None,
            }
        if "date" in start and "date" in end:
            start_date = date.fromisoformat(start["date"])
            end_date = date.fromisoformat(end["date"])  # exclusive
            if end_date <= start_date:
                return None
            return fields | {
                "all_day": True,
                "starts_at": None,
                "ends_at": None,
                "start_date": start_date,
                "end_date": end_date,
            }
    except ValueError:
        return None
    return None


def _within(event: dict[str, Any], start: datetime, end: datetime) -> bool:
    if event["all_day"]:
        return bool(event["start_date"] < end.date() and event["end_date"] > start.date())
    return bool(event["starts_at"] < end and event["ends_at"] > start)


def _occurrence(item: Item) -> str:
    """The occurrence's original start: stable when one occurrence is moved."""
    when = item.get("originalStartTime") or item.get("start") or {}
    return str(when.get("dateTime") or when.get("date") or "")


def _upsert(
    session: AsyncSession,
    known: dict[str, CalendarEvent],
    calendar_id: str,
    item: Item,
    fields: dict[str, Any],
    now: datetime,
) -> int:
    row = known.get(item["id"])
    if row is None:
        row = CalendarEvent(
            id=calendar_event_id(calendar_id, item["id"], _occurrence(item)),
            calendar_id=calendar_id,
            event_id=item["id"],
            created_at=now,
            origin_device=LAPTOP,
            **fields,
            updated_at=now,
            deleted_at=None,
        )
        session.add(row)
        known[item["id"]] = row
        return 1
    same = row.deleted_at is None and all(getattr(row, k) == v for k, v in fields.items())
    if same:
        return 0  # unchanged: no new server_seq, nothing for the devices to pull
    for key, value in fields.items():
        setattr(row, key, value)
    row.deleted_at = None
    row.updated_at = now
    return 1


def _cancel(
    known: dict[str, CalendarEvent], event_id: str, now: datetime, *, exact: bool = False
) -> int:
    """Tombstone an event, or every occurrence of a cancelled series (instance ids are
    `{series id}_{start}`)."""
    count = 0
    for key, row in known.items():
        hit = key == event_id or (not exact and key.startswith(f"{event_id}_"))
        if hit and row.deleted_at is None:
            row.deleted_at = row.updated_at = now
            count += 1
    return count


async def _forget_unread(session: AsyncSession, reading: set[str]) -> int:
    """Tombstone the events of calendars no longer read (switched off, or gone)."""
    stmt = update(CalendarEvent).where(CalendarEvent.deleted_at.is_(None))
    if reading:
        stmt = stmt.where(CalendarEvent.calendar_id.not_in(reading))
    result = await session.execute(stmt.values(deleted_at=func.now(), updated_at=func.now()))
    return int(getattr(result, "rowcount", 0) or 0)
