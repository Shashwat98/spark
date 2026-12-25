"""Calendar read (P3-11, D-097, D-098i), against a fake Google Calendar behind
`httpx.MockTransport`: a full read, incremental changes, cancelled events and series, a
410, the daily full read, the laptop's time zone, calendars switched off, the expired
sign-in parking calmly, Sync now, the worker's schedule and Disconnect."""

import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx
import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import select

from app.config import get_settings
from app.db import get_sessionmaker
from app.models import CalendarEvent, CalendarSync, GoogleAuth
from app.models.calendar import calendar_event_id
from app.services import calendar_read
from app.services import google_calendar as google
from app.worker.runner import Worker

ACCOUNT = "owner@example.com"
TEST = "test@group.calendar.google.com"
SPARK = "spark@group.calendar.google.com"
KOLKATA = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 12, 23, 9, 0, tzinfo=UTC)  # Wednesday, 14:30 in Kolkata


def timed(event_id: str, start: str, end: str, **extra: Any) -> dict[str, Any]:
    return {
        "id": event_id,
        "status": "confirmed",
        "summary": extra.pop("summary", event_id),
        "start": {"dateTime": start},
        "end": {"dateTime": end},
        **extra,
    }


def all_day(event_id: str, start: str, end: str, **extra: Any) -> dict[str, Any]:
    return {
        "id": event_id,
        "status": "confirmed",
        "summary": extra.pop("summary", event_id),
        "start": {"date": start},
        "end": {"date": end},
        **extra,
    }


class FakeCalendar:
    """Google's events list with sync tokens: each change gets a version, and a token
    `tok-N` returns what changed after version N."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.events: dict[str, dict[str, dict[str, Any]]] = {ACCOUNT: {}, TEST: {}, SPARK: {}}
        self.versions: dict[tuple[str, str], int] = {}
        self.version = 0
        self.expired: set[str] = set()  # tokens Google now refuses with 410
        self.refresh = "ok"
        self.down = False
        self.page_size = 2500

    def put(self, calendar: str, item: dict[str, Any]) -> None:
        self.version += 1
        self.events[calendar][item["id"]] = item
        self.versions[(calendar, item["id"])] = self.version

    def cancel(self, calendar: str, event_id: str) -> None:
        self.put(calendar, {"id": event_id, "status": "cancelled"})

    def _list(self, calendar: str, params: dict[str, str]) -> httpx.Response:
        if "syncToken" in params:
            token = params["syncToken"]
            if token in self.expired:
                return httpx.Response(410, json={"error": {"code": 410}})
            after = int(token.removeprefix("tok-"))
            items = [
                e for k, e in self.events[calendar].items() if self.versions[(calendar, k)] > after
            ]
        else:
            low = datetime.fromisoformat(params["timeMin"])
            high = datetime.fromisoformat(params["timeMax"])
            items = [
                e
                for e in self.events[calendar].values()
                if e["status"] != "cancelled" and self._overlaps(e, low, high)
            ]
        start = int(params.get("pageToken", "0"))
        page = items[start : start + self.page_size]
        body: dict[str, Any] = {"items": page}
        if start + self.page_size < len(items):
            body["nextPageToken"] = str(start + self.page_size)
        else:
            body["nextSyncToken"] = f"tok-{self.version}"
        return httpx.Response(200, json=body)

    @staticmethod
    def _overlaps(e: dict[str, Any], low: datetime, high: datetime) -> bool:
        if "dateTime" in e["start"]:
            return bool(
                datetime.fromisoformat(e["start"]["dateTime"]) < high
                and datetime.fromisoformat(e["end"]["dateTime"]) > low
            )
        return bool(
            date.fromisoformat(e["start"]["date"]) < high.date()
            and date.fromisoformat(e["end"]["date"]) > low.date()
        )

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("no network", request=request)
        if str(request.url) == google.TOKEN_URL:
            if self.refresh == "invalid_grant":
                return httpx.Response(400, json={"error": "invalid_grant"})
            return httpx.Response(200, json={"access_token": "access-2", "expires_in": 3599})
        if str(request.url) == google.REVOKE_URL:
            return httpx.Response(200)
        path = request.url.path.removeprefix("/calendar/v3")
        if path == "/users/me/calendarList":
            return httpx.Response(
                200,
                json={
                    "items": [
                        {"id": ACCOUNT, "summary": ACCOUNT, "primary": True, "accessRole": "owner"},
                        {"id": TEST, "summary": "Spark test", "accessRole": "owner"},
                        {"id": SPARK, "summary": "Spark", "accessRole": "owner"},
                    ]
                },
            )
        for calendar in self.events:
            if path in (
                f"/calendars/{calendar}/events",
                f"/calendars/{calendar.replace('@', '%40')}/events",
            ):
                return self._list(calendar, dict(request.url.params))
        return httpx.Response(404)

    def reads(self) -> list[dict[str, str]]:
        """The reads of the calendars chosen (Spark's own is read too: test_calendar_write)."""
        return [
            dict(r.url.params)
            for r in self.requests
            if r.url.path.endswith("/events") and SPARK.split("@")[0] not in r.url.path
        ]


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeCalendar]:
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "client.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "google_client_secret", SecretStr("secret"))
    fake = FakeCalendar()
    google.use_transport(httpx.MockTransport(fake))
    yield fake
    google.use_transport(None)


@pytest.fixture
async def connected(fake: FakeCalendar) -> None:
    """Signed in (as Connect leaves it), reading the test calendar only."""
    async with get_sessionmaker()() as s, s.begin():
        s.add(
            GoogleAuth(
                id=1,
                account=ACCOUNT,
                refresh_token="refresh-1",
                access_token="access-1",
                access_expires_at=datetime.now(UTC) + timedelta(hours=1),
                scope=google.SCOPE,
                connected_at=NOW,
            )
        )
        s.add_all(
            [
                CalendarSync(calendar_id=ACCOUNT, name=ACCOUNT, read=False),
                CalendarSync(calendar_id=TEST, name="Spark test", read=True),
                CalendarSync(calendar_id=SPARK, name="Spark", is_spark=True),
            ]
        )


async def run(now: datetime = NOW, tz: Any = KOLKATA) -> dict[str, int] | None:
    async with google.client() as http, get_sessionmaker()() as s:
        try:
            counts = await calendar_read.sync(s, http, now=now, tz=tz)
            return counts and {k: counts[k] for k in ("changed", "removed")}
        finally:
            await s.commit()


async def events(include_deleted: bool = False) -> dict[str, CalendarEvent]:
    async with get_sessionmaker()() as s:
        rows = await s.scalars(select(CalendarEvent))
        return {r.event_id: r for r in rows if include_deleted or r.deleted_at is None}


async def sync_row(calendar_id: str = TEST) -> CalendarSync:
    async with get_sessionmaker()() as s:
        row = await s.get(CalendarSync, calendar_id)
        assert row is not None
        return row


@pytest.mark.usefixtures("connected")
async def test_a_first_read_keeps_the_window_of_events(fake: FakeCalendar) -> None:
    task = uuid.uuid4()
    fake.put(TEST, timed("standup", "2026-12-23T10:00:00+05:30", "2026-12-23T10:30:00+05:30"))
    fake.put(TEST, all_day("holiday", "2026-12-25", "2026-12-26", summary="Christmas"))
    fake.put(
        TEST,
        timed(
            "lunch",
            "2026-12-23T13:00:00+05:30",
            "2026-12-23T14:00:00+05:30",
            transparency="transparent",
            summary="",
        ),
    )
    fake.put(
        TEST,
        timed(
            "run",
            "2026-12-24T07:00:00+05:30",
            "2026-12-24T07:45:00+05:30",
            extendedProperties={"private": {"spark_task_id": str(task)}},
        ),
    )
    fake.put(TEST, timed("old", "2026-12-01T10:00:00+05:30", "2026-12-01T11:00:00+05:30"))
    fake.put(TEST, timed("far", "2027-03-01T10:00:00+05:30", "2027-03-01T11:00:00+05:30"))
    fake.put(ACCOUNT, timed("private", "2026-12-23T18:00:00+05:30", "2026-12-23T19:00:00+05:30"))

    assert await run() == {"changed": 4, "removed": 0}

    got = await events()
    assert set(got) == {"standup", "holiday", "lunch", "run"}  # in the window, read calendars
    standup = got["standup"]
    assert standup.starts_at == datetime(2026, 12, 23, 4, 30, tzinfo=UTC)
    assert standup.ends_at == datetime(2026, 12, 23, 5, 0, tzinfo=UTC)
    assert standup.busy and not standup.all_day and standup.origin_device == "laptop"
    assert standup.id == calendar_event_id(TEST, "standup", "2026-12-23T10:00:00+05:30")
    holiday = got["holiday"]
    assert holiday.all_day and holiday.start_date == date(2026, 12, 25)
    assert holiday.end_date == date(2026, 12, 26) and holiday.title == "Christmas"
    assert got["lunch"].title == "Busy" and got["lunch"].busy is False  # untitled, free
    assert got["run"].spark_task_id == task

    # the window: 7 days back to 8 weeks ahead, in the laptop's time zone, expanded
    (params,) = fake.reads()
    assert params["timeMin"] == "2026-12-16T00:00:00+05:30"
    assert params["timeMax"] == "2027-02-18T00:00:00+05:30"
    assert params["singleEvents"] == "true" and "syncToken" not in params
    row = await sync_row()
    assert row.sync_token == f"tok-{fake.version}" and row.last_synced_at == NOW


@pytest.mark.usefixtures("connected")
async def test_later_reads_take_only_the_changes(fake: FakeCalendar) -> None:
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    fake.put(TEST, timed("b", "2026-12-23T12:00:00+05:30", "2026-12-23T13:00:00+05:30"))
    fake.put(TEST, timed("c", "2026-12-24T12:00:00+05:30", "2026-12-24T13:00:00+05:30"))
    await run()
    seq_before = {k: e.server_seq for k, e in (await events()).items()}

    fake.put(TEST, timed("a", "2026-12-23T15:00:00+05:30", "2026-12-23T16:00:00+05:30"))  # moved
    fake.put(TEST, timed("d", "2026-12-26T09:00:00+05:30", "2026-12-26T10:00:00+05:30"))  # new
    fake.cancel(TEST, "b")
    fake.put(TEST, timed("c", "2027-04-01T12:00:00+05:30", "2027-04-01T13:00:00+05:30"))  # far

    assert await run(NOW + timedelta(minutes=10)) == {"changed": 2, "removed": 2}

    assert fake.reads()[-1]["syncToken"].startswith("tok-")
    assert "timeMin" not in fake.reads()[-1]
    live = await events()
    assert set(live) == {"a", "d"}
    assert live["a"].starts_at == datetime(2026, 12, 23, 9, 30, tzinfo=UTC)
    # a moved event keeps its row; the devices see the change
    assert live["a"].id == calendar_event_id(TEST, "a", "2026-12-23T10:00:00+05:30")
    assert live["a"].server_seq > seq_before["a"]
    every = await events(include_deleted=True)
    assert every["b"].deleted_at is not None and every["c"].deleted_at is not None


@pytest.mark.usefixtures("connected")
async def test_an_unchanged_event_isnt_sent_to_the_devices_again(fake: FakeCalendar) -> None:
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    await run()
    before = (await events())["a"].server_seq
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))

    assert await run(NOW + timedelta(minutes=10)) == {"changed": 0, "removed": 0}
    assert (await events())["a"].server_seq == before


@pytest.mark.usefixtures("connected")
async def test_recurring_events_are_read_one_occurrence_at_a_time(fake: FakeCalendar) -> None:
    for day in (23, 24, 25):
        start = f"2026-12-{day}T08:00:00+05:30"
        fake.put(
            TEST,
            timed(
                f"gym_202612{day}T023000Z",
                start,
                f"2026-12-{day}T09:00:00+05:30",
                summary="Gym",
                recurringEventId="gym",
                originalStartTime={"dateTime": start},
            ),
        )
    await run()
    assert len(await events()) == 3

    # one occurrence moved: same row, found by its original start
    fake.put(
        TEST,
        timed(
            "gym_20261224T023000Z",
            "2026-12-24T18:00:00+05:30",
            "2026-12-24T19:00:00+05:30",
            summary="Gym",
            recurringEventId="gym",
            originalStartTime={"dateTime": "2026-12-24T08:00:00+05:30"},
        ),
    )
    await run(NOW + timedelta(minutes=10))
    moved = (await events())["gym_20261224T023000Z"]
    assert moved.id == calendar_event_id(TEST, moved.event_id, "2026-12-24T08:00:00+05:30")
    assert moved.starts_at == datetime(2026, 12, 24, 12, 30, tzinfo=UTC)

    # the whole series cancelled: Google may send only the series' id
    fake.cancel(TEST, "gym")
    await run(NOW + timedelta(minutes=20))
    assert await events() == {}


@pytest.mark.usefixtures("connected")
async def test_a_410_reads_everything_again(fake: FakeCalendar) -> None:
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    fake.put(TEST, timed("b", "2026-12-23T12:00:00+05:30", "2026-12-23T13:00:00+05:30"))
    await run()
    token = (await sync_row()).sync_token
    assert token is not None
    fake.expired.add(token)
    del fake.events[TEST]["b"]  # gone without a trace an incremental read would show
    fake.put(TEST, timed("c", "2026-12-24T12:00:00+05:30", "2026-12-24T13:00:00+05:30"))

    await run(NOW + timedelta(minutes=10))

    assert [("syncToken" in p) for p in fake.reads()] == [False, True, False]
    assert set(await events()) == {"a", "c"}
    assert (await sync_row()).sync_token == f"tok-{fake.version}" != token


@pytest.mark.usefixtures("connected")
async def test_each_new_day_reads_the_window_afresh(fake: FakeCalendar) -> None:
    await run()
    later = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
    far = "2027-03-05T10:00:00+05:30"
    fake.put(TEST, timed("now-in-reach", far, "2027-03-05T11:00:00+05:30"))

    await run(NOW + timedelta(hours=1))  # same day: incremental, and it's still too far
    assert "now-in-reach" not in await events()

    await run(later)  # a new day in Kolkata: the window moved on
    assert "timeMin" in fake.reads()[-1]
    assert "now-in-reach" in await events()
    lists = [r for r in fake.requests if r.url.path.endswith("/calendarList")]
    assert len(lists) == 2  # the calendars looked at again with each day's full read


@pytest.mark.usefixtures("connected")
async def test_the_day_turns_in_the_laptops_time_zone(fake: FakeCalendar) -> None:
    await run(datetime(2026, 12, 23, 17, 0, tzinfo=UTC))  # 22:30 on the 23rd in Kolkata
    await run(datetime(2026, 12, 23, 18, 40, tzinfo=UTC))  # 00:10 on the 24th there
    first, second = fake.reads()
    assert first["timeMin"] == "2026-12-16T00:00:00+05:30"
    assert second["timeMin"] == "2026-12-17T00:00:00+05:30"  # a full read for the new day

    await run(datetime(2026, 12, 23, 19, 0, tzinfo=UTC), tz=UTC)  # still the 23rd in UTC
    assert "syncToken" in fake.reads()[-1]


@pytest.mark.usefixtures("connected")
async def test_a_calendar_switched_off_lets_its_events_go(fake: FakeCalendar) -> None:
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    fake.put(SPARK, timed("task", "2026-12-23T12:00:00+05:30", "2026-12-23T13:00:00+05:30"))
    await run()
    assert set(await events()) == {"a", "task"}  # added to Spark's calendar by hand: an event

    async with get_sessionmaker()() as s, s.begin():
        await google.set_read(s, {TEST: False})
    await run(NOW + timedelta(minutes=10))

    assert set(await events()) == {"task"}  # Spark's own calendar is always read
    assert (await sync_row()).sync_token is None  # switched on again, it reads afresh


@pytest.mark.usefixtures("connected")
async def test_an_expired_sign_in_waits_calmly(
    fake: FakeCalendar, auth_client: AsyncClient
) -> None:
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    await run()
    fake.refresh = "invalid_grant"
    async with get_sessionmaker()() as s, s.begin():
        auth = await s.get(GoogleAuth, 1)
        assert auth is not None
        auth.access_expires_at = datetime.now(UTC) - timedelta(minutes=1)

    response = await auth_client.post("/api/calendar/sync")

    assert response.status_code == 200
    assert response.json()["state"] == "needs_reconnect"
    assert set(await events()) == {"a"}  # what was read stays until Reconnect
    with pytest.raises(google.NeedsReconnect):
        await run(NOW + timedelta(minutes=10))


@pytest.mark.usefixtures("connected")
async def test_google_out_of_reach_keeps_what_was_read(
    fake: FakeCalendar, auth_client: AsyncClient
) -> None:
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    await run()
    fake.down = True

    state = (await auth_client.post("/api/calendar/sync")).json()

    assert state["state"] == "connected" and state["problem"] == google.UNREACHABLE
    assert set(await events()) == {"a"}


@pytest.mark.usefixtures("connected")
async def test_sync_now_reads_and_settings_shows_when(
    fake: FakeCalendar, auth_client: AsyncClient
) -> None:
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    assert (await auth_client.get("/api/calendar")).json()["last_synced_at"] is None

    state = (await auth_client.post("/api/calendar/sync")).json()

    assert state["last_synced_at"] is not None and state["problem"] is None
    assert len(fake.reads()) == 1


@pytest.mark.usefixtures("connected")
async def test_pages_are_all_read(fake: FakeCalendar) -> None:
    fake.page_size = 2
    for i in range(5):
        fake.put(TEST, timed(f"e{i}", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    await run()
    assert len(await events()) == 5
    assert (await sync_row()).sync_token == f"tok-{fake.version}"


@pytest.mark.usefixtures("connected")
async def test_the_worker_reads_while_connected(fake: FakeCalendar) -> None:
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    worker = Worker(get_sessionmaker(), lambda: _true(), handlers={})

    assert await worker.calendar_if_due() is True
    assert set(await events()) == {"a"}

    fake.down = True
    assert await worker.calendar_if_due() is False  # remembered for Settings, never raised
    async with get_sessionmaker()() as s:
        auth = await s.get(GoogleAuth, 1)
        assert auth is not None and auth.last_error == google.UNREACHABLE


async def test_the_worker_does_nothing_when_not_connected(fake: FakeCalendar) -> None:
    worker = Worker(get_sessionmaker(), lambda: _true(), handlers={})
    assert await worker.calendar_if_due() is False
    assert fake.requests == []


@pytest.mark.usefixtures("connected")
async def test_disconnect_lets_the_events_go(fake: FakeCalendar, auth_client: AsyncClient) -> None:
    fake.put(TEST, timed("a", "2026-12-23T10:00:00+05:30", "2026-12-23T11:00:00+05:30"))
    await run()

    await auth_client.post("/api/calendar/disconnect")

    assert await events() == {}
    assert (await events(include_deleted=True))["a"].deleted_at is not None


async def _true() -> bool:
    return True
