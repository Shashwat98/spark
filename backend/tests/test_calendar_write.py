"""Calendar write (P3-12, D-097, D-112), against a fake Google Calendar: timed tasks to the
Spark calendar and back, the privacy guard, last-write-wins, repeating tasks, removing what's
still to come, no duplicate after a crash, and the switch in Settings."""

import json
import re
import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import httpx
import pytest
from dateutil.rrule import rrulestr
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import select

from app.config import get_settings
from app.db import get_sessionmaker
from app.models import CalendarSync, Node, Task
from app.services import calendar_read, calendar_write
from app.services import google_calendar as google
from app.services import settings as preferences
from app.services.calendar_write import Slot, canonical_rule, incoming, outgoing
from tests.factories import syncable
from tests.test_calendar_read import (
    KOLKATA,
    NOW,
    SPARK,
    TEST,
    FakeCalendar,
    connected,
    events,
    timed,
)

__all__ = ["connected"]  # the fixture, shared with the read's tests

THU = date(2026, 12, 24)  # NOW is Wednesday the 23rd, 14:30 in Kolkata
BEFORE = NOW - timedelta(hours=2)
SECRET = "SECRET"  # in everything that must never leave

# All that may be in an event Spark sends (D-097).
# `status` is only ever "confirmed", on one occurrence that comes back after a skip (D-114).
MAY_LEAVE = {"summary", "start", "end", "recurrence", "extendedProperties", "status"}


class GoogleCalendar(FakeCalendar):
    """Adds the Spark calendar's writes: events kept whole, listed one occurrence at a time."""

    def __init__(self) -> None:
        super().__init__()
        self.spark: dict[str, dict[str, Any]] = {}
        self.seq = 0
        self.at = NOW  # Google's clock, for `updated`
        self.refuse: set[str] = set()  # titles Google answers with a 400
        self.crash_after_insert = False
        self.sparks = [SPARK]  # the Spark calendars that exist
        self.writes: list[tuple[str, dict[str, Any]]] = []
        # A series' changed occurrences: event id → instance id → its own fields. As the real
        # Google does (seen 2026-12-27), a new time or rule for the series forgets them all.
        self.changed: dict[str, dict[str, dict[str, Any]]] = {}

    # ---- as Google's own apps change it

    def touch(self, event_id: str, **fields: Any) -> None:
        self.version += 1
        event = self.spark[event_id]
        if any(k in fields and fields[k] != event.get(k) for k in ("start", "recurrence")):
            self.changed.pop(event_id, None)
        event |= fields
        event |= {"etag": f'"{self.version}"', "updated": self.at.isoformat()}
        event["v"] = self.version

    def move(self, event_id: str, start: str, end: str, **fields: Any) -> None:
        zone = {"timeZone": "Asia/Kolkata"}
        self.touch(
            event_id, start={"dateTime": start} | zone, end={"dateTime": end} | zone, **fields
        )

    def touch_day(self, instance_id: str, **fields: Any) -> None:
        """Change one occurrence, by its id (`{series}_{original start}`)."""
        series = instance_id.rpartition("_")[0]
        self.touch(series)
        own = self.changed.setdefault(series, {}).setdefault(instance_id, {})
        own |= fields | {"updated": self.at.isoformat()}

    def day(self, instance_id: str) -> dict[str, Any]:
        """One occurrence as it is now."""
        event = self.spark[instance_id.rpartition("_")[0]]
        year = timedelta(days=366)
        found = {i["id"]: i for i in self._instances(event, NOW - year, NOW + year)}
        return found[instance_id]

    def delete(self, event_id: str) -> None:
        self.touch(event_id, status="cancelled")

    def add(self, **fields: Any) -> str:
        self.seq += 1
        event_id = f"ev{self.seq}"
        self.spark[event_id] = {"id": event_id, "status": "confirmed"} | fields
        self.touch(event_id)
        return event_id

    def live(self) -> list[dict[str, Any]]:
        return [e for e in self.spark.values() if e["status"] != "cancelled"]

    # ---- the API

    @staticmethod
    def _clean(event: dict[str, Any]) -> dict[str, Any]:
        out = {k: v for k, v in event.items() if k != "v"}
        for side in ("start", "end"):
            if side in out:
                out[side] = {k: v for k, v in out[side].items() if v is not None}
        if not out.get("recurrence"):
            out.pop("recurrence", None)
        return out

    def _instances(
        self, event: dict[str, Any], low: datetime, high: datetime
    ) -> list[dict[str, Any]]:
        if event["status"] == "cancelled":
            return [{"id": event["id"], "status": "cancelled"}]
        clean = self._clean(event)
        if "recurrence" not in clean:
            return [clean]
        start = datetime.fromisoformat(event["start"]["dateTime"])
        length = datetime.fromisoformat(event["end"]["dateTime"]) - start
        rule = rrulestr(event["recurrence"][0], dtstart=start.astimezone(UTC))
        del clean["recurrence"]
        own = self.changed.get(event["id"], {})
        instances = [
            clean
            | {
                "id": f"{event['id']}_{day.strftime('%Y%m%dT%H%M%SZ')}",
                "recurringEventId": event["id"],
                "start": {"dateTime": day.isoformat()},
                "end": {"dateTime": (day + length).isoformat()},
                "originalStartTime": {"dateTime": day.isoformat()},
            }
            for day in rule.between(low.astimezone(UTC), high.astimezone(UTC))
        ]
        return [i | own.get(i["id"], {}) for i in instances]

    def _list_spark(self, params: dict[str, str]) -> httpx.Response:
        if wanted := params.get("privateExtendedProperty"):
            key, _, value = wanted.partition("=")
            hits = [
                self._clean(e)
                for e in self.live()
                if e.get("extendedProperties", {}).get("private", {}).get(key) == value
            ]
            return httpx.Response(200, json={"items": hits})
        token = params.get("syncToken")
        after = int(token.removeprefix("tok-")) if token else 0
        low = datetime.fromisoformat(params.get("timeMin", "2026-12-16T00:00:00+05:30"))
        high = datetime.fromisoformat(params.get("timeMax", "2027-02-18T00:00:00+05:30"))
        items = [
            i
            for e in self.spark.values()
            if e["v"] > after and (token or e["status"] != "cancelled")
            for i in self._instances(e, low, high)
            if token or self._overlaps(i, low, high)
            if token or i["status"] != "cancelled" or params.get("showDeleted") == "true"
        ]
        return httpx.Response(200, json={"items": items, "nextSyncToken": f"tok-{self.version}"})

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/calendar/v3").replace("%40", "@")
        if path == "/calendars" and request.method == "POST":
            self.sparks.append(f"spark{len(self.sparks) + 1}@group.calendar.google.com")
            self.spark = {}
            return httpx.Response(200, json={"id": self.sparks[-1], "summary": "Spark"})
        if path == "/users/me/calendarList":
            listed = json.loads(super().__call__(request).content)["items"]
            listed = [c for c in listed if c["id"] != SPARK or SPARK in self.sparks]
            return httpx.Response(200, json={"items": listed})
        match = re.fullmatch(r"/calendars/(spark[^/]*)/events(?:/(.+))?", path)
        if match is None or self.down:
            return super().__call__(request)
        self.requests.append(request)
        calendar, event_id = match.groups()
        if calendar not in self.sparks:
            return httpx.Response(404)
        if request.method == "GET" and event_id is None:
            return self._list_spark(dict(request.url.params))
        if request.method == "POST":
            body = json.loads(request.content)
            self.writes.append(("POST", body))
            if body["summary"] in self.refuse:
                return httpx.Response(400, json={"error": {"errors": [{"reason": "invalid"}]}})
            event_id = self.add(**body)
            if self.crash_after_insert:
                raise RuntimeError("the laptop went to sleep")  # Google has it; Spark doesn't know
            return httpx.Response(200, json=self._clean(self.spark[event_id]))
        if event_id and event_id.endswith("/instances"):
            start = datetime.fromisoformat(request.url.params["originalStart"]).astimezone(UTC)
            instance_id = f"{event_id.removesuffix('/instances')}_{start:%Y%m%dT%H%M%SZ}"
            try:
                return httpx.Response(200, json={"items": [self.day(instance_id)]})
            except KeyError:
                return httpx.Response(200, json={"items": []})
        if event_id and event_id not in self.spark and "_" in event_id:
            if request.method == "DELETE":
                self.writes.append(("DELETE", {}))
                self.touch_day(event_id, status="cancelled")
                return httpx.Response(204)
            assert request.method == "PATCH"
            body = json.loads(request.content)
            self.writes.append(("PATCH", body))
            self.touch_day(event_id, **body)
            return httpx.Response(200, json=self._clean(self.day(event_id)))
        event = self.spark.get(event_id or "")
        if event is None:
            return httpx.Response(404)
        if request.method == "GET":
            return httpx.Response(200, json=self._clean(event))
        if event["status"] == "cancelled":
            return httpx.Response(410)
        if request.method == "DELETE":
            self.writes.append(("DELETE", {}))
            self.delete(event["id"])
            return httpx.Response(204)
        assert request.method == "PATCH"
        body = json.loads(request.content)
        self.writes.append(("PATCH", body))
        self.touch(event["id"], **body)
        return httpx.Response(200, json=self._clean(event))


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> Iterator[GoogleCalendar]:
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "client.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "google_client_secret", SecretStr("secret"))
    fake = GoogleCalendar()
    google.use_transport(httpx.MockTransport(fake))
    yield fake
    google.use_transport(None)
    for _, body in fake.writes:  # the privacy guard, on every write of every test here
        assert set(body) <= MAY_LEAVE
        assert SECRET not in json.dumps(body)
        assert body.get("status") in (None, "confirmed")


async def add_task(**fields: Any) -> uuid.UUID:
    values = syncable(
        title="Run",
        notes=f"{SECRET} notes",
        due_date=THU,
        start_time=time(18, 0),
        status="open",
        created_at=BEFORE,
        updated_at=BEFORE,
    )
    async with get_sessionmaker()() as s, s.begin():
        s.add(task := Task(**values | fields))
        return task.id


async def edit(task_id: uuid.UUID, at: datetime, **fields: Any) -> None:
    async with get_sessionmaker()() as s, s.begin():
        task = await s.get(Task, task_id)
        assert task is not None
        for key, value in fields.items():
            setattr(task, key, value)
        task.updated_at = at


async def get(task_id: uuid.UUID) -> Task:
    async with get_sessionmaker()() as s:
        task = await s.get(Task, task_id)
        assert task is not None
        return task


async def sync(minutes: int = 0, tz: Any = KOLKATA) -> dict[str, int]:
    async with google.client() as http, get_sessionmaker()() as s:
        try:
            counts = await calendar_read.sync(s, http, now=NOW + timedelta(minutes=minutes), tz=tz)
            assert counts is not None
            return counts
        finally:
            await s.commit()


async def switch(on: bool) -> None:
    async with get_sessionmaker()() as s, s.begin():
        await preferences.set_calendar_send_tasks(s, on)


# ---------------------------------------------------------------- the privacy guard


def test_an_outgoing_event_holds_the_slot_and_nothing_else() -> None:
    task_id = uuid.uuid4()
    slot = Slot("Run", THU, time(18, 0), 45, "FREQ=WEEKLY;BYDAY=MO,TH", "Asia/Kolkata")
    assert outgoing(task_id, slot).body == {
        "summary": "Run",
        "start": {
            "dateTime": "2026-12-24T18:00:00+05:30",
            "timeZone": "Asia/Kolkata",
            "date": None,
        },
        "end": {"dateTime": "2026-12-24T18:45:00+05:30", "timeZone": "Asia/Kolkata", "date": None},
        "recurrence": ["RRULE:FREQ=WEEKLY;BYDAY=MO,TH"],
        "extendedProperties": {"private": {"spark_task_id": str(task_id)}},
    }
    assert set(Slot.__dataclass_fields__) == {"title", "day", "at", "minutes", "rule", "zone"}


def test_only_calendar_write_sends_events() -> None:
    """Nothing else in the app writes to a calendar: one builder, one sender."""
    app = Path(calendar_write.__file__).parents[1]
    calling = re.compile(r'google\.call\([^)]*"(?:POST|PUT|PATCH|DELETE)"')
    senders = {p.name for p in app.rglob("*.py") if calling.search(p.read_text("utf-8"))}
    assert senders == {"calendar_write.py"}
    source = Path(calendar_write.__file__).read_text("utf-8")
    assert len(re.findall(r'"(?:POST|PATCH)"', source)) == 2  # both inside `_write`
    assert source.count("json=") == 2
    assert source.count("return OutgoingEvent(") == 2  # `outgoing`, and `ending` (a rule only)


@pytest.mark.usefixtures("connected")
async def test_notes_goal_and_area_never_leave(fake: GoogleCalendar) -> None:
    async with get_sessionmaker()() as s, s.begin():
        goal = Node(**syncable(type="goal", title=f"{SECRET} goal", body=f"{SECRET} why"))
        s.add(goal)
    await add_task(goal_id=goal.id, est_minutes=45)
    await sync()
    sent = "".join(r.content.decode() + str(r.url) for r in fake.requests)
    assert len(fake.live()) == 1 and SECRET not in sent and str(goal.id) not in sent


# ---------------------------------------------------------------- Spark → Google


@pytest.mark.usefixtures("connected")
async def test_a_timed_task_becomes_an_event_once(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    before = await get(task_id)

    assert (await sync())["sent"] == 1

    (event,) = fake.live()
    assert event["summary"] == "Run"
    assert event["start"]["dateTime"] == "2026-12-24T18:00:00+05:30"
    assert event["end"]["dateTime"] == "2026-12-24T18:30:00+05:30"  # 30 min by default
    task = await get(task_id)
    assert task.calendar is not None and task.calendar["event_id"] == event["id"]
    assert task.calendar["etag"] and task.calendar["synced_at"]
    assert task.updated_at == before.updated_at  # not an edit: a device's edit still wins
    assert task.server_seq > before.server_seq  # but the devices learn it's in Google

    for n in (10, 20):  # reading back what it wrote changes nothing on either side
        counts = await sync(n)
        assert (counts["sent"], counts["tasks"], counts["changed"]) == (0, 0, 0)
    assert await events() == {}  # it shows as the task, and isn't busy time twice
    assert len(fake.writes) == 1


@pytest.mark.usefixtures("connected")
async def test_only_timed_open_live_tasks_from_today_on_are_sent(fake: GoogleCalendar) -> None:
    await add_task(title="untimed", start_time=None)
    await add_task(title="done", status="done")
    await add_task(title="paused", status="archived")
    await add_task(title="deleted", deleted_at=BEFORE)
    await add_task(title="last week", due_date=date(2026, 12, 18))
    await add_task(title="this morning", due_date=NOW.date(), start_time=time(9, 0))
    await sync()
    assert [e["summary"] for e in fake.live()] == ["this morning"]


@pytest.mark.usefixtures("connected")
async def test_an_edit_in_spark_changes_the_event(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await sync()
    # an offline edit, made before the last sync but pushed after it, is still sent
    await edit(task_id, BEFORE + timedelta(minutes=1), title="Long run", est_minutes=90)
    assert (await sync(10))["sent"] == 1
    (event,) = fake.live()
    assert event["summary"] == "Long run" and event["end"]["dateTime"].startswith(
        "2026-12-24T19:30"
    )
    await edit(task_id, NOW, area_id=None, notes=f"{SECRET} more")  # nothing Google knows of
    assert (await sync(20))["sent"] == 0


@pytest.mark.usefixtures("connected")
@pytest.mark.parametrize(
    "change",
    [
        {"status": "done"},
        {"status": "archived"},
        {"deleted_at": NOW},
        {"start_time": None},
        {"start_time": None, "due_date": None},
    ],
)
async def test_a_task_thats_no_longer_due_takes_its_future_event_away(
    fake: GoogleCalendar, change: dict[str, Any]
) -> None:
    task_id = await add_task()
    await sync()
    await edit(task_id, NOW, **change)
    assert (await sync(10))["sent"] == 1
    assert fake.live() == [] and (await get(task_id)).calendar is None
    assert (await sync(20))["tasks"] == 0  # reading its own deletion back changes nothing
    after = await get(task_id)
    assert after.updated_at == NOW and all(getattr(after, k) == v for k, v in change.items())


@pytest.mark.usefixtures("connected")
async def test_a_past_event_stays(fake: GoogleCalendar) -> None:
    task_id = await add_task(due_date=NOW.date(), start_time=time(9, 0))
    await sync()
    await edit(task_id, NOW, status="done")
    assert (await sync(10))["sent"] == 0
    assert len(fake.live()) == 1


# ---------------------------------------------------------------- Google → Spark


@pytest.mark.usefixtures("connected")
async def test_a_move_in_google_moves_the_task(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await sync()
    event_id = fake.live()[0]["id"]
    fake.at = NOW + timedelta(minutes=5)
    fake.move(
        event_id,
        "2026-12-26T07:15:00+05:30",
        "2026-12-26T08:15:00+05:30",
        summary="Morning run",
        description="kept in Google",
    )

    counts = await sync(10)

    assert (counts["tasks"], counts["sent"]) == (1, 0)
    task = await get(task_id)
    assert (task.title, task.due_date, task.start_time) == (
        "Morning run",
        date(2026, 12, 26),
        time(7, 15),
    )
    assert task.est_minutes == 60  # the length comes back too (the owner's choice)
    assert task.notes == f"{SECRET} notes" and task.status == "open"
    assert task.updated_at == fake.at and task.origin_device == "laptop"
    assert (await sync(20))["tasks"] == 0


@pytest.mark.usefixtures("connected")
async def test_a_move_alone_leaves_a_task_without_a_length(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await sync()
    fake.move(fake.live()[0]["id"], "2026-12-24T19:00:00+05:30", "2026-12-24T19:30:00+05:30")
    await sync(10)
    task = await get(task_id)
    assert task.start_time == time(19, 0) and task.est_minutes is None


@pytest.mark.usefixtures("connected")
async def test_google_wins_when_only_google_moved_it(fake: GoogleCalendar) -> None:
    """A later edit to something Google doesn't know (its area) isn't a conflict."""
    task_id = await add_task()
    await sync()
    fake.at = NOW + timedelta(minutes=1)
    fake.move(fake.live()[0]["id"], "2026-12-24T20:00:00+05:30", "2026-12-24T20:30:00+05:30")
    await edit(task_id, NOW + timedelta(minutes=5), notes=f"{SECRET} later")
    await sync(10)
    task = await get(task_id)
    assert task.start_time == time(20, 0)
    assert task.updated_at > NOW + timedelta(minutes=5)  # so the devices take it


@pytest.mark.usefixtures("connected")
@pytest.mark.parametrize(("spark_at", "winner"), [(2, "google"), (8, "spark")])
async def test_both_moved_the_last_write_wins(
    fake: GoogleCalendar, spark_at: int, winner: str
) -> None:
    task_id = await add_task()
    await sync()
    fake.at = NOW + timedelta(minutes=5)
    fake.move(fake.live()[0]["id"], "2026-12-24T20:00:00+05:30", "2026-12-24T20:30:00+05:30")
    await edit(task_id, NOW + timedelta(minutes=spark_at), start_time=time(6, 0))
    await sync(10)
    hour = 20 if winner == "google" else 6
    assert (await get(task_id)).start_time == time(hour, 0)
    assert fake.live()[0]["start"]["dateTime"] == f"2026-12-24T{hour:02}:00:00+05:30"
    assert len(fake.live()) == 1


@pytest.mark.usefixtures("connected")
async def test_an_event_deleted_in_google_unschedules_the_task(fake: GoogleCalendar) -> None:
    task_id = await add_task(est_minutes=45)
    await sync()
    fake.delete(fake.live()[0]["id"])
    assert (await sync(10))["tasks"] == 1
    task = await get(task_id)
    assert task.start_time is None and task.calendar is None
    assert task.deleted_at is None and task.status == "open" and task.due_date == THU
    assert task.est_minutes == 45
    assert (await sync(20))["sent"] == 0 and fake.live() == []


@pytest.mark.usefixtures("connected")
async def test_deleted_in_google_then_moved_in_spark_comes_back(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await sync()
    fake.at = NOW + timedelta(minutes=1)
    fake.delete(fake.live()[0]["id"])
    await edit(task_id, NOW + timedelta(minutes=5), start_time=time(6, 0))
    await sync(10)
    assert (await get(task_id)).start_time == time(6, 0)
    assert [e["start"]["dateTime"] for e in fake.live()] == ["2026-12-24T06:00:00+05:30"]


@pytest.mark.usefixtures("connected")
async def test_a_deletion_between_full_reads_is_noticed(fake: GoogleCalendar) -> None:
    """The next day's full read doesn't list deletions: a linked event it didn't show is
    looked at by itself. One that's only too far ahead to be listed is left alone."""
    gone = await add_task()
    far = await add_task(title="Far", due_date=date(2027, 6, 1))
    await sync()
    fake.delete(next(e["id"] for e in fake.live() if e["summary"] == "Run"))
    await sync(24 * 60)
    assert (await get(gone)).start_time is None
    assert (await get(far)).start_time == time(18, 0)


@pytest.mark.usefixtures("connected")
async def test_made_all_day_in_google_keeps_the_day_without_a_time(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await sync()
    fake.touch(fake.live()[0]["id"], start={"date": "2026-12-25"}, end={"date": "2026-12-26"})
    await sync(10)
    task = await get(task_id)
    assert task.due_date == date(2026, 12, 25) and task.start_time is None
    assert fake.live() == []  # untimed, so not in the calendar


@pytest.mark.usefixtures("connected")
async def test_an_event_added_in_google_stays_an_event(fake: GoogleCalendar) -> None:
    fake.add(**{k: v for k, v in timed("x", *SIX_TO_SEVEN, summary="Dinner").items() if k != "id"})
    await sync()
    (row,) = (await events()).values()
    assert row.title == "Dinner" and row.spark_task_id is None
    async with get_sessionmaker()() as s:
        assert (await s.scalars(select(Task))).all() == []


SIX_TO_SEVEN = ("2026-12-24T18:00:00+05:30", "2026-12-24T19:00:00+05:30")


@pytest.mark.usefixtures("connected")
async def test_a_copy_of_a_tasks_event_is_an_event(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await sync()
    original = fake.live()[0]
    copy = {k: v for k, v in original.items() if k not in ("id", "v", "etag", "updated")}
    copy_id = fake.add(**copy | {"summary": "Run (copy)"})
    await sync(10)
    assert (await get(task_id)).title == "Run"
    shown = await events()
    assert set(shown) == {copy_id} and shown[copy_id].spark_task_id is None
    assert len(fake.live()) == 2


# ---------------------------------------------------------------- repeating tasks

WEEKLY = {
    "title": "Gym",
    "due_date": None,
    "starts_on": date(2026, 12, 22),  # a Tuesday: the first real day is Wednesday
    "rrule": "FREQ=WEEKLY;BYDAY=WE,FR",
    "start_time": time(7, 0),
}


@pytest.mark.usefixtures("connected")
async def test_a_repeating_task_is_one_series(fake: GoogleCalendar) -> None:
    task_id = await add_task(**WEEKLY)
    await sync()
    (event,) = fake.live()
    assert event["recurrence"] == ["RRULE:FREQ=WEEKLY;BYDAY=WE,FR"]
    assert event["start"] == {
        "dateTime": "2026-12-23T07:00:00+05:30",
        "timeZone": "Asia/Kolkata",
    }
    for n in (10, 20):
        counts = await sync(n)
        assert (counts["sent"], counts["tasks"]) == (0, 0)
    assert await events() == {} and len(fake.writes) == 1
    # a rule Google reworded is the same rule
    fake.touch(event["id"], recurrence=["RRULE:FREQ=WEEKLY;WKST=SU;INTERVAL=1;BYDAY=FR,WE"])
    counts = await sync(30)
    assert (counts["sent"], counts["tasks"]) == (0, 0)
    assert (await get(task_id)).rrule == "FREQ=WEEKLY;BYDAY=WE,FR"


@pytest.mark.usefixtures("connected")
async def test_a_series_changed_in_google_changes_the_task(fake: GoogleCalendar) -> None:
    task_id = await add_task(**WEEKLY)
    await sync()
    fake.at = NOW + timedelta(minutes=1)
    fake.move(
        fake.live()[0]["id"],
        "2026-12-24T08:00:00+05:30",
        "2026-12-24T08:30:00+05:30",
        recurrence=["RRULE:FREQ=WEEKLY;UNTIL=20270131T182959Z;BYDAY=TU,TH"],
    )
    await sync(10)
    task = await get(task_id)
    assert task.rrule == "FREQ=WEEKLY;BYDAY=TU,TH;UNTIL=20270131"
    assert (task.starts_on, task.start_time, task.due_date) == (THU, time(8, 0), None)
    counts = await sync(20)
    assert (counts["sent"], counts["tasks"]) == (0, 0)


@pytest.mark.usefixtures("connected")
async def test_a_rule_spark_cant_hold_is_ignored(fake: GoogleCalendar) -> None:
    task_id = await add_task(**WEEKLY)
    await sync()
    fake.at = NOW + timedelta(minutes=1)
    fake.move(
        fake.live()[0]["id"],
        "2026-12-24T08:00:00+05:30",
        "2026-12-24T08:30:00+05:30",
        recurrence=["RRULE:FREQ=HOURLY;COUNT=3"],
    )
    await sync(10)
    task = await get(task_id)
    assert task.rrule == "FREQ=WEEKLY;BYDAY=WE,FR" and task.starts_on == date(2026, 12, 22)
    assert task.start_time == time(8, 0)  # what it can hold still comes
    assert (await sync(20))["sent"] == 0


# ---------------------------------------------------------------- one occurrence (D-114)


def change(
    day: str | None = None, at: str | None = None, minutes: int | None = None
) -> dict[str, Any]:
    return {"skip": day is None, "day": day, "start_time": at, "est_minutes": minutes}


def on(event: dict[str, Any]) -> tuple[str, int]:
    """Its start in Kolkata and its length."""
    start, end = (datetime.fromisoformat(event[k]["dateTime"]) for k in ("start", "end"))
    local = start.astimezone(KOLKATA)
    return f"{local:%Y-%m-%d %H:%M}", round((end - start).total_seconds() / 60)


def instance(event_id: str, day: str, at: str = "18:00") -> str:
    start = datetime.fromisoformat(f"{day}T{at}:00+05:30").astimezone(UTC)
    return f"{event_id}_{start:%Y%m%dT%H%M%SZ}"


DAILY: dict[str, Any] = {
    "due_date": None,
    "starts_on": THU,
    "rrule": "FREQ=DAILY",
    "est_minutes": 45,
}


@pytest.mark.usefixtures("connected")
async def test_one_days_changes_go_to_google(fake: GoogleCalendar) -> None:
    changes = {"2026-12-25": change("2026-12-26", "07:30", 20), "2026-12-27": change()}
    task_id = await add_task(**DAILY, exceptions=changes)
    await sync()
    (event,) = fake.live()  # one series still
    moved, skipped = instance(event["id"], "2026-12-25"), instance(event["id"], "2026-12-27")
    assert on(fake.day(moved)) == ("2026-12-26 07:30", 20)
    assert fake.day(skipped)["status"] == "cancelled"
    assert on(fake.day(instance(event["id"], "2026-12-26"))) == ("2026-12-26 18:00", 45)
    writes = len(fake.writes)
    for n in (10, 20):
        counts = await sync(n)
        assert (counts["sent"], counts["tasks"]) == (0, 0)
    assert len(fake.writes) == writes and await events() == {}

    await edit(task_id, NOW + timedelta(minutes=25), exceptions=None)  # Undo
    await sync(30)
    assert on(fake.day(moved)) == ("2026-12-25 18:00", 45)
    assert fake.day(skipped)["status"] == "confirmed"
    assert (await sync(40))["sent"] == 0


@pytest.mark.usefixtures("connected")
async def test_moving_every_week_keeps_the_one_day_changes(fake: GoogleCalendar) -> None:
    changes = {"2026-12-25": change("2026-12-26", "07:30"), "2026-12-27": change()}
    task_id = await add_task(**DAILY, exceptions=changes)
    await sync()
    await edit(task_id, NOW + timedelta(minutes=5), start_time=time(19, 0))
    await sync(10)
    (event,) = fake.live()
    assert on(fake.day(instance(event["id"], "2026-12-25", "19:00"))) == ("2026-12-26 07:30", 45)
    assert fake.day(instance(event["id"], "2026-12-27", "19:00"))["status"] == "cancelled"
    assert on(fake.day(instance(event["id"], "2026-12-28", "19:00"))) == ("2026-12-28 19:00", 45)
    counts = await sync(20)
    assert (counts["sent"], counts["tasks"]) == (0, 0)
    assert (await get(task_id)).exceptions == changes


@pytest.mark.usefixtures("connected")
async def test_one_day_changed_in_google_comes_back(fake: GoogleCalendar) -> None:
    task_id = await add_task(**DAILY)
    await sync()
    before = await get(task_id)
    (event,) = fake.live()
    fake.at = NOW + timedelta(minutes=5)
    moved = instance(event["id"], "2026-12-25")
    fake.touch_day(
        moved,
        start={"dateTime": "2026-12-26T09:00:00+05:30"},
        end={"dateTime": "2026-12-26T09:45:00+05:30"},
    )
    fake.touch_day(instance(event["id"], "2026-12-27"), status="cancelled")
    counts = await sync(10)
    assert (counts["tasks"], counts["sent"]) == (1, 0)
    task = await get(task_id)
    want = {"2026-12-25": change("2026-12-26", "09:00"), "2026-12-27": change()}
    assert task.exceptions == want
    assert (task.start_time, task.rrule) == (before.start_time, before.rrule)
    assert task.updated_at > before.updated_at and await events() == {}

    counts = await sync(60 * 24)  # the next day's full read finds the skipped day too
    assert (counts["tasks"], counts["sent"]) == (0, 0)
    assert (await get(task_id)).exceptions == want

    fake.changed[event["id"]].pop(moved)  # put back in Google
    fake.touch(event["id"])
    await sync(60 * 24 + 10)
    assert (await get(task_id)).exceptions == {"2026-12-27": change()}


@pytest.mark.usefixtures("connected")
@pytest.mark.parametrize(("spark_at", "wins"), [(3, "09:00"), (7, "21:00")])
async def test_one_day_changed_on_both_sides_the_last_write_wins(
    fake: GoogleCalendar, spark_at: int, wins: str
) -> None:
    task_id = await add_task(**DAILY)
    await sync()
    moved = instance(fake.live()[0]["id"], "2026-12-25")
    fake.at = NOW + timedelta(minutes=5)
    fake.touch_day(
        moved,
        start={"dateTime": "2026-12-25T09:00:00+05:30"},
        end={"dateTime": "2026-12-25T09:45:00+05:30"},
    )
    mine = {"2026-12-25": change("2026-12-25", "21:00")}
    await edit(task_id, NOW + timedelta(minutes=spark_at), exceptions=mine)
    await sync(10)
    assert (await get(task_id)).exceptions == {"2026-12-25": change("2026-12-25", wins)}
    assert on(fake.day(moved)) == (f"2026-12-25 {wins}", 45)
    assert (await sync(20))["sent"] == 0


@pytest.mark.usefixtures("connected")
async def test_the_series_moved_in_google_puts_its_days_back(fake: GoogleCalendar) -> None:
    task_id = await add_task(**DAILY, exceptions={"2026-12-25": change("2026-12-26", "07:30")})
    await sync()
    fake.at = NOW + timedelta(minutes=5)
    fake.move(fake.live()[0]["id"], "2026-12-24T20:00:00+05:30", "2026-12-24T20:45:00+05:30")
    await sync(10)
    task = await get(task_id)
    assert (task.start_time, task.exceptions) == (time(20, 0), None)
    assert (await sync(20))["sent"] == 0


@pytest.mark.usefixtures("connected")
async def test_no_longer_repeating_in_google_drops_the_changes(fake: GoogleCalendar) -> None:
    task_id = await add_task(**DAILY, exceptions={"2026-12-25": change()})
    await sync()
    fake.at = NOW + timedelta(minutes=5)
    fake.touch(fake.live()[0]["id"], recurrence=[])
    await sync(10)
    task = await get(task_id)
    assert (task.rrule, task.due_date, task.exceptions) == (None, THU, None)


@pytest.mark.usefixtures("connected")
async def test_a_series_deleted_in_google_unschedules_the_task(fake: GoogleCalendar) -> None:
    task_id = await add_task(**WEEKLY)
    await sync()
    fake.delete(fake.live()[0]["id"])
    await sync(10)
    task = await get(task_id)
    assert task.start_time is None and task.rrule == WEEKLY["rrule"] and task.status == "open"


@pytest.mark.usefixtures("connected")
async def test_a_paused_series_ends_now_and_comes_back(fake: GoogleCalendar) -> None:
    """Pausing a goal archives its repeating tasks: what's been stays, the rest goes."""
    task_id = await add_task(**WEEKLY)
    await sync()
    event_id = fake.live()[0]["id"]
    await edit(task_id, NOW, status="archived")
    assert (await sync(10))["sent"] == 1
    assert fake.writes[-1] == (
        "PATCH",
        {"recurrence": ["RRULE:FREQ=WEEKLY;BYDAY=WE,FR;UNTIL=20261223T091000Z"]},
    )
    counts = await sync(20)
    assert (counts["sent"], counts["tasks"]) == (0, 0)
    assert (await get(task_id)).status == "archived"

    await edit(task_id, NOW + timedelta(minutes=25), status="open")
    assert (await sync(30))["sent"] == 1
    (event,) = fake.live()
    assert event["id"] == event_id
    assert event["recurrence"] == ["RRULE:FREQ=WEEKLY;BYDAY=WE,FR"]


@pytest.mark.usefixtures("connected")
async def test_a_series_not_begun_is_deleted(fake: GoogleCalendar) -> None:
    task_id = await add_task(**WEEKLY | {"starts_on": THU})
    await sync()
    await edit(task_id, NOW, status="archived")
    await sync(10)
    assert fake.live() == [] and (await get(task_id)).calendar is None


@pytest.mark.usefixtures("connected")
async def test_a_task_that_starts_and_stops_repeating(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await sync()
    await edit(task_id, NOW, due_date=None, starts_on=THU, rrule="FREQ=DAILY")
    await sync(10)
    assert fake.live()[0]["recurrence"] == ["RRULE:FREQ=DAILY"]
    await edit(task_id, NOW + timedelta(minutes=11), due_date=THU, starts_on=None, rrule=None)
    await sync(20)
    assert fake.live()[0]["recurrence"] == [] and len(fake.live()) == 1


def test_rules_and_zones_read_back_as_they_were_sent() -> None:
    new_york = "America/New_York"
    slots = [
        Slot("A", THU, time(23, 45), 30, None, "Asia/Kolkata"),
        Slot("B", THU, time(0, 0), 1440, "FREQ=DAILY;UNTIL=20270110", new_york),
        Slot("C", date(2027, 3, 14), time(1, 30), 60, None, new_york),  # the clocks change
        Slot("D", date(2026, 12, 31), time(18, 0), 30, "FREQ=MONTHLY;BYDAY=-1TH", "Europe/London"),
        Slot("E", THU, time(18, 0), 30, "FREQ=WEEKLY;BYDAY=TH;INTERVAL=2;WKST=SU", new_york),
    ]
    blank = {"title": "", "minutes": 5, "rule": None}
    for slot in slots:
        like = Slot(day=THU, at=None, zone=slot.zone, **blank)  # type: ignore[arg-type]
        assert incoming(outgoing(uuid.uuid4(), slot).body, like) == slot
        assert Slot.from_json(json.loads(json.dumps(slot.to_json()))) == slot
    assert canonical_rule("FREQ=WEEKLY", THU) == "FREQ=WEEKLY;BYDAY=TH"


@pytest.mark.usefixtures("connected")
async def test_travelling_keeps_the_time_of_day(fake: GoogleCalendar) -> None:
    """The laptop in a new zone: 18:00 is 18:00 there (a task's time has no zone), and an
    event nobody touched isn't read as moved."""
    task_id = await add_task()
    await sync()
    await sync(10, tz=ZoneInfo("Europe/London"))
    assert (await get(task_id)).start_time == time(18, 0)
    assert fake.live()[0]["start"]["dateTime"] == "2026-12-24T18:00:00+00:00"


# ---------------------------------------------------------------- when things go wrong


@pytest.mark.usefixtures("connected")
async def test_no_duplicate_after_a_crash_between_write_and_save(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    fake.crash_after_insert = True
    with pytest.raises(RuntimeError):
        async with google.client() as http, get_sessionmaker()() as s:  # dies: nothing saved
            await calendar_read.sync(s, http, now=NOW, tz=KOLKATA)
    assert len(fake.live()) == 1 and (await get(task_id)).calendar is None
    fake.crash_after_insert = False

    # found again by the read; and by the lookup, for a change made since
    await edit(task_id, NOW + timedelta(minutes=5), start_time=time(19, 0))
    await sync(10)
    (event,) = fake.live()
    assert event["start"]["dateTime"] == "2026-12-24T19:00:00+05:30"
    link = (await get(task_id)).calendar
    assert link is not None and link["event_id"] == event["id"]
    assert [method for method, _ in fake.writes].count("POST") == 1


@pytest.mark.usefixtures("connected")
async def test_the_lookup_alone_prevents_a_duplicate(fake: GoogleCalendar) -> None:
    """An event past the read's window isn't listed, so only the lookup can find it."""
    task_id = await add_task(due_date=date(2027, 6, 1))
    await sync()
    await sync(5)  # the read is past the insert
    await edit(task_id, BEFORE, calendar=None)  # as if the link had never been saved
    await sync(10)
    assert len(fake.live()) == 1
    assert [method for method, _ in fake.writes] == ["POST", "PATCH"]


@pytest.mark.usefixtures("connected")
async def test_a_crash_then_the_task_is_deleted_leaves_nothing(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await sync()
    await edit(task_id, NOW, calendar=None, deleted_at=NOW)
    async with get_sessionmaker()() as s, s.begin():
        row = await s.get(CalendarSync, SPARK)
        assert row is not None
        row.sync_token = None
    await sync(10)
    assert fake.live() == []


@pytest.mark.usefixtures("connected")
async def test_google_out_of_reach_half_way_keeps_what_was_written(fake: GoogleCalendar) -> None:
    first = await add_task(title="First", created_at=BEFORE - timedelta(hours=1))
    second = await add_task(title="Second")
    real = fake.add

    def then_down(**fields: Any) -> str:
        fake.down = True
        return real(**fields)

    fake.add = then_down  # type: ignore[method-assign]
    with pytest.raises(google.Unreachable):
        await sync()
    assert (await get(first)).calendar is not None and (await get(second)).calendar is None
    fake.down, fake.add = False, real  # type: ignore[method-assign]
    await sync(10)
    assert sorted(e["summary"] for e in fake.live()) == ["First", "Second"]


@pytest.mark.usefixtures("connected")
async def test_one_event_google_refuses_doesnt_hold_up_the_rest(fake: GoogleCalendar) -> None:
    await add_task(title="Odd", created_at=BEFORE - timedelta(hours=1))
    await add_task(title="Fine")
    fake.refuse = {"Odd"}
    await sync()
    assert [e["summary"] for e in fake.live()] == ["Fine"]


@pytest.mark.usefixtures("connected")
async def test_the_spark_calendar_deleted_in_google_is_made_again(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await sync()
    fake.sparks = []
    await sync(10)
    task = await get(task_id)
    assert task.start_time == time(18, 0)  # not taken for unscheduled
    assert task.calendar is not None and task.calendar["calendar_id"] == fake.sparks[-1]
    assert len(fake.live()) == 1


@pytest.mark.usefixtures("connected")
async def test_events_are_written_to_the_spark_calendar_only(fake: GoogleCalendar) -> None:
    task_id = await add_task()
    await add_task(**WEEKLY)
    await sync()
    await edit(task_id, NOW, status="done")
    await sync(10)
    written = [r for r in fake.requests if r.method != "GET" and "/calendars/" in r.url.path]
    assert len(written) == 3
    assert all(r.url.path.startswith("/calendar/v3/calendars/spark") for r in written)
    assert fake.events[TEST] == {}


# ---------------------------------------------------------------- Settings


@pytest.mark.usefixtures("connected")
async def test_switched_off_the_future_events_go_and_on_again_they_return(
    fake: GoogleCalendar, auth_client: AsyncClient
) -> None:
    once = await add_task()
    been = await add_task(title="Earlier", due_date=NOW.date(), start_time=time(9, 0))
    series = await add_task(**WEEKLY)
    await sync()
    try:
        state = (await auth_client.patch("/api/calendar", json={"send_tasks": False})).json()
        assert state["send_tasks"] is False
        await sync(10)
        left = {e["summary"]: e for e in fake.live()}
        assert set(left) == {"Earlier", "Gym"}
        assert "UNTIL=20261223T091000Z" in left["Gym"]["recurrence"][0]
        for task_id in (once, been, series):
            assert (await get(task_id)).start_time is not None  # the tasks keep their times
        assert (await sync(20))["sent"] == 0

        await auth_client.patch("/api/calendar", json={"send_tasks": True})
        await sync(30)
        assert sorted(e["summary"] for e in fake.live()) == ["Earlier", "Gym", "Run"]
        assert (await auth_client.get("/api/calendar")).json()["send_tasks"] is True
    finally:
        await switch(True)  # settings are kept between tests
