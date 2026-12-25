"""Calendar write (P3-12, D-097, D-098g–i, D-112): Spark's timed tasks in the Spark
calendar, and the changes made to them in Google.

`calendar_read.sync` runs both halves: `settle` takes the Spark calendar's changes into the
tasks, then `send` brings Google up to date with the tasks.

- **What may leave the laptop** is a `Slot`: a title, a day, a time, a length, a repeat rule
  and the time zone they're in. `outgoing` is the only function that builds an event and
  `_write` the only one that sends one, and `_write` takes nothing else. A task's notes, its
  goal, its area, nodes and the journal never reach either (tests/test_calendar_write.py).
- **One event a task.** The event carries `spark_task_id`, and the task keeps the link in
  `tasks.calendar`: the calendar, the event, its etag, and `sent`, the slot both sides last
  agreed on. Before inserting, the event is looked up by `spark_task_id`, so a crash between
  writing to Google and saving the link can't add a second one.
- **Who changed it** is read against `sent`, not from clocks: only one side changed means
  that side's change stands. Both changed: the last write wins (Google's `updated` against
  the task's `updated_at`, D-098i).
- **One occurrence** moved or deleted in Google stays Google's own; only changes to the whole
  series come back (the owner's choice, until P3-14 can store an exception).
- **Removing** takes away what's still to come: a future event is deleted, a series that has
  begun is ended now, and a past event stays as it was.
"""

import uuid
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from typing import Any
from urllib.parse import quote
from zoneinfo import ZoneInfo

import httpx
import tzlocal  # comes with APScheduler (D-024); names the laptop's zone, also on Windows
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Task
from app.services import google_calendar as google
from app.services.errors import Invalid
from app.services.tasks import normalise_rrule, parse_rrule

DEFAULT_MINUTES = 30  # D-098g
MAX_MINUTES = 24 * 60  # what a task's est_minutes can hold
MAX_TITLE = 200  # what a task's title can hold
TASK_KEY = "spark_task_id"
LAPTOP = "laptop"

_WEEKDAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")

Item = dict[str, Any]
Link = dict[str, Any]


# ---------------------------------------------------------------- the slot


@dataclass(frozen=True)
class Slot:
    """All that Google may know about a task (D-097), in one time zone."""

    title: str
    day: date  # a repeating task's first occurrence
    at: time | None  # None only for an event made all-day in Google
    minutes: int
    rule: str | None  # canonical, day-level (UNTIL as a date)
    zone: str  # IANA name

    def to_json(self) -> dict[str, Any]:
        return asdict(self) | {
            "day": self.day.isoformat(),
            "at": self.at.strftime("%H:%M") if self.at else None,
        }

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Slot":
        return cls(
            title=data["title"],
            day=date.fromisoformat(data["day"]),
            at=time.fromisoformat(data["at"]) if data["at"] else None,
            minutes=data["minutes"],
            rule=data["rule"],
            zone=data["zone"],
        )

    def starts(self) -> datetime:
        return datetime.combine(self.day, self.at or time(), ZoneInfo(self.zone))


def zone_name(tz: tzinfo) -> str:
    """The zone's IANA name: Google needs one to repeat an event across clock changes."""
    if isinstance(tz, ZoneInfo) and tz.key:
        return tz.key
    if tz is UTC:
        return "UTC"
    return tzlocal.get_localzone_name() or "UTC"


def canonical_rule(rule: str, day: date) -> str:
    """One spelling per rule, so a rule Google reworded isn't taken for a change."""
    parts = dict(p.split("=", 1) for p in normalise_rrule(rule).split(";"))
    if parts.get("INTERVAL") == "1":
        del parts["INTERVAL"]
    if "INTERVAL" not in parts or parts["FREQ"] != "WEEKLY":
        parts.pop("WKST", None)  # the week's first day only matters every n weeks
    if parts["FREQ"] == "WEEKLY":
        days = parts.get("BYDAY", _WEEKDAYS[day.weekday()]).split(",")
        parts["BYDAY"] = ",".join(sorted(days, key=lambda d: (_WEEKDAYS.index(d[-2:]), d)))
    if "UNTIL" in parts:
        parts["UNTIL"] = parts["UNTIL"][:8]
    first = parts.pop("FREQ")
    return ";".join([f"FREQ={first}", *(f"{k}={parts[k]}" for k in sorted(parts))])


def _next_day(rule: str, starts_on: date, day: date) -> date | None:
    """The rule's first occurrence on or after `day`."""
    found = parse_rrule(rule, starts_on).after(datetime.combine(day, time()), inc=True)
    return found.date() if found else None


def wanted(task: Task, zone: str) -> Slot | None:
    """The event a task should have in Google, or None: live, open (a paused goal's repeating
    tasks are archived), with a day and a time."""
    if task.deleted_at is not None or task.status != "open" or task.start_time is None:
        return None
    rule: str | None = None
    if task.rrule is not None:
        if task.starts_on is None:
            return None
        # Google shows a series' start day even when the rule skips it, so send a real one.
        day = _next_day(task.rrule, task.starts_on, task.starts_on)
        if day is None:
            return None
        rule = canonical_rule(task.rrule, day)
    elif task.due_date is not None:
        day = task.due_date
    else:
        return None
    return Slot(
        title=task.title,
        day=day,
        at=task.start_time.replace(second=0, microsecond=0),
        minutes=task.est_minutes or DEFAULT_MINUTES,
        rule=rule,
        zone=zone,
    )


# ---------------------------------------------------------------- the privacy guard


@dataclass(frozen=True)
class OutgoingEvent:
    """What `_write` sends. Made only by `outgoing` and `ending`."""

    body: dict[str, Any]


def outgoing(task_id: uuid.UUID, slot: Slot) -> OutgoingEvent:
    """The one place an event for Google is built (D-097): title, date, time, length,
    recurrence and the task's id, nothing else. It's given a slot, never a task."""
    start = slot.starts()
    end = (start.astimezone(UTC) + timedelta(minutes=slot.minutes)).astimezone(start.tzinfo)
    return OutgoingEvent(
        {
            "summary": slot.title,
            "start": {"dateTime": start.isoformat(), "timeZone": slot.zone, "date": None},
            "end": {"dateTime": end.isoformat(), "timeZone": slot.zone, "date": None},
            "recurrence": [_google_rule(slot)] if slot.rule else [],
            "extendedProperties": {"private": {TASK_KEY: str(task_id)}},
        }
    )


def ending(slot: Slot, now: datetime) -> OutgoingEvent:
    """End a series now: its past stays, nothing more comes. Only its repeat rule is sent."""
    if slot.at is None:
        until = (now.astimezone(ZoneInfo(slot.zone)).date() - timedelta(days=1)).strftime("%Y%m%d")
    else:
        until = now.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    kept = [p for p in (slot.rule or "").split(";") if not p.startswith(("UNTIL=", "COUNT="))]
    return OutgoingEvent({"recurrence": [f"RRULE:{';'.join(kept)};UNTIL={until}"]})


def _google_rule(slot: Slot) -> str:
    """The rule as Google takes it for a timed event: UNTIL is a moment, in UTC."""
    parts = []
    for part in (slot.rule or "").split(";"):
        if part.startswith("UNTIL="):
            last = datetime.strptime(part[6:14], "%Y%m%d").date()
            moment = datetime.combine(last, time(23, 59, 59), ZoneInfo(slot.zone))
            part = f"UNTIL={moment.astimezone(UTC).strftime('%Y%m%dT%H%M%SZ')}"
        parts.append(part)
    return "RRULE:" + ";".join(parts)


async def _write(
    session: AsyncSession,
    http: httpx.AsyncClient,
    calendar_id: str,
    event: OutgoingEvent,
    event_id: str | None = None,
) -> Item:
    """Insert an event, or patch the one named. {} when that one is gone from Google."""
    if event_id is None:  # nothing to clear on a new one
        body = {
            k: {a: b for a, b in v.items() if b is not None} if isinstance(v, dict) else v
            for k, v in event.body.items()
        }
        return await google.call(session, http, "POST", _path(calendar_id), json=body)
    return await google.call(
        session, http, "PATCH", _path(calendar_id, event_id), json=event.body, missing_ok=True
    )


def _path(calendar_id: str, event_id: str | None = None) -> str:
    path = f"/calendars/{quote(calendar_id, safe='')}/events"
    return f"{path}/{quote(event_id, safe='')}" if event_id else path


# ---------------------------------------------------------------- reading an event back


def incoming(event: Item, like: Slot) -> Slot:
    """An event from Google as a slot, in `like`'s zone. What a task can't hold keeps `like`'s
    value: no title, and a repeat rule Spark doesn't support (with the day it starts)."""
    zone = ZoneInfo(like.zone)
    start, end = event.get("start") or {}, event.get("end") or {}
    at: time | None = None
    minutes = like.minutes
    if "dateTime" in start:
        begins = datetime.fromisoformat(start["dateTime"]).astimezone(zone)
        ends = datetime.fromisoformat(end["dateTime"])
        day, at = begins.date(), begins.time().replace(second=0, microsecond=0)
        minutes = min(round((ends - begins).total_seconds() / 60), MAX_MINUTES)
    else:
        day = date.fromisoformat(start["date"])
    title = (event.get("summary") or "").strip()[:MAX_TITLE].strip() or like.title
    rule: str | None = None
    if lines := event.get("recurrence"):
        if held := _hold_rule(lines, day, at, zone):
            rule, day = held
        elif like.rule:
            rule, day = like.rule, like.day
    return Slot(title=title, day=day, at=at, minutes=minutes, rule=rule, zone=like.zone)


def _hold_rule(
    lines: Sequence[str], day: date, at: time | None, zone: ZoneInfo
) -> tuple[str, date] | None:
    """Google's repeat lines as (rule, first day), or None when a task can't hold them.
    EXDATE lines are single occurrences taken out: Google's own (see the module notes)."""
    rules = [line for line in lines if line.upper().startswith("RRULE")]
    if len(rules) != 1 or any(line.upper().startswith("RDATE") for line in lines):
        return None
    parts = []
    for part in rules[0].partition(":")[2].upper().split(";"):
        if part.startswith("UNTIL=") and part.endswith("Z"):
            moment = datetime.strptime(part[6:], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
            local = moment.astimezone(zone)
            last = local.date()
            if at is not None and local.time() < at:
                last -= timedelta(days=1)  # it ends before that day's occurrence
            part = f"UNTIL={last.strftime('%Y%m%d')}"
        parts.append(part)
    try:
        rule = canonical_rule(";".join(parts), day)
        first = _next_day(rule, day, day)
    except (Invalid, ValueError):
        return None
    return (rule, first) if first else None


def _take(task: Task, theirs: Slot, updated: datetime | None, now: datetime) -> None:
    """Google's version of the event becomes the task's. Its length is only written when it
    differs, so a task with no length of its own keeps none."""
    task.title = theirs.title
    task.start_time = theirs.at
    if theirs.rule is None:
        task.due_date, task.starts_on, task.rrule = theirs.day, None, None
    else:
        mine = wanted(task, theirs.zone)
        if mine is None or (mine.rule, mine.day) != (theirs.rule, theirs.day):
            task.due_date, task.starts_on, task.rrule = None, theirs.day, theirs.rule
    if theirs.minutes != (task.est_minutes or DEFAULT_MINUTES):
        task.est_minutes = theirs.minutes
    _stamp(task, updated, now)


def _stamp(task: Task, updated: datetime | None, now: datetime) -> None:
    """Changed when Google says, but always later than the row was, so devices take it."""
    task.updated_at = max(updated or now, task.updated_at + timedelta(milliseconds=1))
    task.origin_device = LAPTOP


# ---------------------------------------------------------------- Google → Spark


def task_id_of(item: Item) -> uuid.UUID | None:
    value = ((item.get("extendedProperties") or {}).get("private") or {}).get(TASK_KEY)
    try:
        return uuid.UUID(value) if value else None
    except ValueError:
        return None


def _gone(event: Item) -> bool:
    return not event or event.get("status") == "cancelled"


def _updated(event: Item) -> datetime | None:
    return datetime.fromisoformat(event["updated"]) if event.get("updated") else None


def _linked(task: Task, calendar_id: str) -> Link | None:
    """The task's link, if it's to this calendar (a Spark calendar made anew starts afresh)."""
    link = task.calendar
    return link if link and link.get("calendar_id") == calendar_id else None


async def settle(
    session: AsyncSession,
    http: httpx.AsyncClient,
    calendar_id: str,
    items: list[Item],
    *,
    full: bool,
    now: datetime,
    tz: tzinfo,
) -> tuple[list[Item], int]:
    """Take what changed in the Spark calendar into the tasks. Returns the items that aren't a
    task's event (they stay events, D-098i), and how many tasks changed."""
    zone = zone_name(tz)
    links = {
        str(link["event_id"]): task
        for task in await session.scalars(select(Task).where(Task.calendar.is_not(None)))
        if (link := _linked(task, calendar_id))
    }
    others: list[Item] = []
    found: dict[str, tuple[Task, Item | None]] = {}  # event id → its task, and it if whole
    adopted: set[uuid.UUID] = set()
    seen: set[str] = set()
    for item in items:
        event_id = str(item["id"])
        series = str(item.get("recurringEventId") or event_id)
        if item.get("status") == "cancelled":
            if series not in links:
                series = event_id.rpartition("_")[0]  # an instance: `{series}_{start}`
            if series in links:
                found.setdefault(series, (links[series], None))
            others.append(item)  # it may be one of the events kept as events
            continue
        if series in links:
            task: Task | None = links[series]
        else:
            task_id = task_id_of(item)
            task = await session.get(Task, task_id) if task_id else None
            if task is not None and (_linked(task, calendar_id) or task.id in adopted):
                task = None  # a copy of a task's event, or a split series: an event of its own
        if task is None:
            others.append(_as_event(item))
            continue
        if series not in links:
            adopted.add(task.id)
            links[series] = task
            others.append({"id": series, "status": "cancelled"})  # if it was kept as an event
        seen.add(series)
        whole = None if item.get("recurringEventId") else item
        found.setdefault(series, (task, whole))
    if full:  # a linked event this read didn't show: out of the window, or gone
        for event_id, owner in links.items():
            link = _linked(owner, calendar_id)
            if event_id not in seen and link and not link.get("ended") and wanted(owner, zone):
                found.setdefault(event_id, (owner, None))
    changed = 0
    for event_id, (owner, whole) in found.items():
        event = whole or await google.call(
            session, http, "GET", _path(calendar_id, event_id), missing_ok=True
        )
        changed += await _settle_one(session, owner, calendar_id, event, zone, now)
    await session.flush()
    return others, changed


def _as_event(item: Item) -> Item:
    """Without the task's id, so Today shows it as the event it is."""
    return {k: v for k, v in item.items() if k != "extendedProperties"}


async def _settle_one(
    session: AsyncSession,
    task: Task,
    calendar_id: str,
    event: Item,
    zone: str,
    now: datetime,
) -> bool:
    """Compare one event with its task. Returns whether the task changed."""
    await session.refresh(task, with_for_update=True)  # a device may have just pushed it
    link = _linked(task, calendar_id)
    sent = Slot.from_json(link["sent"]) if link else None
    mine = wanted(task, zone)
    # changed in Spark since they last agreed (or an event found again after a crash)
    in_spark = sent is None or mine != replace(sent, zone=zone)
    updated = _updated(event)

    if _gone(event):
        task.calendar = None
        if link is None or link.get("ended") or mine is None:
            return False
        if in_spark and (updated is None or task.updated_at > updated):
            return False  # changed in Spark since: `send` puts it back
        task.start_time = None  # deleted in Google: unscheduled, never deleted (D-098i)
        _stamp(task, updated, now)
        return True

    if link and (link.get("ended") or link.get("etag") == event.get("etag")):
        return False  # what Spark itself wrote
    if sent is not None and incoming(event, sent) == sent:
        task.calendar = _link(calendar_id, event, sent, now)
        return False  # something Spark doesn't keep changed (a colour, a reminder)

    theirs = incoming(event, mine or (replace(sent, zone=zone) if sent else _blank(task, zone)))
    task.calendar = _link(calendar_id, event, theirs, now)
    if task.deleted_at is not None or task.status != "open" or mine == theirs:
        return False
    if in_spark and (updated is None or task.updated_at >= updated):
        return False  # Spark's is the last write: `send` sees the difference
    _take(task, theirs, updated, now)
    return True


def _blank(task: Task, zone: str) -> Slot:
    """Stands in for what an event leaves out, for a task with no slot of its own."""
    return Slot(task.title, date.min, None, task.est_minutes or DEFAULT_MINUTES, None, zone)


def _link(calendar_id: str, event: Item, sent: Slot, now: datetime, **extra: Any) -> Link:
    return {
        "calendar_id": calendar_id,
        "event_id": event["id"],
        "etag": event.get("etag"),
        "synced_at": now.isoformat(),
        "sent": sent.to_json(),
    } | extra


# ---------------------------------------------------------------- Spark → Google


async def send(
    session: AsyncSession,
    http: httpx.AsyncClient,
    calendar_id: str,
    *,
    on: bool,
    now: datetime,
    tz: tzinfo,
) -> int:
    """Bring the Spark calendar up to date with the tasks. With sending switched off, every
    event still to come is removed. Returns how many events were written or removed."""
    zone = zone_name(tz)
    tasks = await session.scalars(
        select(Task)
        .where(
            or_(
                Task.calendar.is_not(None),
                and_(
                    Task.start_time.is_not(None),
                    Task.status == "open",
                    Task.deleted_at.is_(None),
                ),
            )
        )
        .order_by(Task.created_at)
        .execution_options(populate_existing=True)
    )
    count = 0
    # Kept aside until the end, so the rows aren't locked while Google answers. If this
    # stops half way, what was written is still saved; a crash is caught by the lookup.
    links: list[tuple[Task, Link | None]] = []
    try:
        for task in tasks.all():
            before = _linked(task, calendar_id)
            slot = wanted(task, zone) if on else None
            try:
                after = await _send_one(session, http, calendar_id, task.id, before, slot, now)
            except google.Refused:
                continue  # Google won't take this one; it mustn't hold up the rest
            if after != task.calendar:
                links.append((task, after))
            count += after != before
    finally:
        for task, link in links:
            task.calendar = link
        await session.flush()
    return count


async def _send_one(
    session: AsyncSession,
    http: httpx.AsyncClient,
    calendar_id: str,
    task_id: uuid.UUID,
    link: Link | None,
    slot: Slot | None,
    now: datetime,
) -> Link | None:
    """Write, change or remove one task's event if it needs it; returns the task's link."""
    if slot is None:
        return await _remove(session, http, calendar_id, link, now) if link else None
    if link and not link.get("ended") and link["sent"] == slot.to_json():
        return link
    event_id: str | None = link["event_id"] if link else None
    if link and link.get("ended"):  # ended when it was paused or untimed; is it still there?
        path = _path(calendar_id, link["event_id"])
        if _gone(await google.call(session, http, "GET", path, missing_ok=True)):
            link, event_id = None, None
    if link is None:
        today = now.astimezone(ZoneInfo(slot.zone)).date()
        if not _reaches(slot, today):
            return None  # already past: nothing to put in the calendar
        event_id = await _find(session, http, calendar_id, task_id)
    event = await _write(session, http, calendar_id, outgoing(task_id, slot), event_id)
    if not event:
        return link  # deleted in Google meanwhile: the next read unschedules the task
    return _link(calendar_id, event, slot, now)


def _reaches(slot: Slot, today: date) -> bool:
    if slot.rule is None:
        return slot.day >= today
    return _next_day(slot.rule, slot.day, max(slot.day, today)) is not None


async def _find(
    session: AsyncSession, http: httpx.AsyncClient, calendar_id: str, task_id: uuid.UUID
) -> str | None:
    """The task's event if it's in Google already (a crash before the link was saved)."""
    params = {"privateExtendedProperty": f"{TASK_KEY}={task_id}", "showDeleted": "false"}
    data = await google.call(session, http, "GET", _path(calendar_id), params=params)
    events = [e for e in data.get("items", []) if not _gone(e) and not e.get("recurringEventId")]
    return str(events[0]["id"]) if events else None


async def _remove(
    session: AsyncSession, http: httpx.AsyncClient, calendar_id: str, link: Link, now: datetime
) -> Link | None:
    """Take away what's still to come of an event; its past stays."""
    if link.get("ended"):
        return link
    sent = Slot.from_json(link["sent"])
    starts = sent.starts()
    if sent.at is None:
        ahead = sent.day >= now.astimezone(ZoneInfo(sent.zone)).date()
    else:
        ahead = starts > now
    if ahead:
        path = _path(calendar_id, link["event_id"])
        await google.call(session, http, "DELETE", path, missing_ok=True)
        return None
    if sent.rule is None:
        return link  # it's been: leave it in the calendar as it was
    event = await _write(session, http, calendar_id, ending(sent, now), link["event_id"])
    return _link(calendar_id, event, sent, now, ended=True) if event else None
