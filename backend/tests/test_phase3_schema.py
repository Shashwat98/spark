"""Phase 3 schema (P3-01): task times, the laptop's calendar rows, goal plan metadata."""

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_sessionmaker
from app.models import CalendarEvent, CalendarSync, Task
from app.models.calendar import calendar_event_id
from app.schemas.goals import GoalMeta, MilestoneMeta, TargetMeta
from tests.api import new_id
from tests.factories import syncable
from tests.test_phase2_schema import refused
from tests.test_sync import at, change, pull, push

DAY = "2026-12-23"


def task_row(**fields: Any) -> dict[str, Any]:
    return {
        "id": new_id(),
        "title": "Practice scales",
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    } | fields


def timed_event(**fields: Any) -> CalendarEvent:
    start = datetime(2026, 12, 23, 18, 0, tzinfo=UTC)
    return CalendarEvent(
        **syncable(
            calendar_id="primary",
            event_id=uuid.uuid4().hex,
            title="Dentist",
            all_day=False,
            starts_at=start,
            ends_at=start + timedelta(hours=1),
            origin_device="laptop",
        )
        | fields
    )


def rows_of(pulled: dict[str, Any], table: str) -> list[dict[str, Any]]:
    return [c["row"] for c in pulled["changes"] if c["table"] == table]


async def stored_task(task_id: str) -> Task:
    async with get_sessionmaker()() as session:
        task = await session.get(Task, uuid.UUID(task_id))
        assert task is not None
        return task


# ---------------------------------------------------------------- the ticket's acceptance tests


async def test_a_tasks_time_round_trips_between_devices(auth_client: AsyncClient) -> None:
    row = task_row(due_date=DAY, start_time="18:30:00", est_minutes=45)

    result = await push(auth_client, change("tasks", row))

    assert result["rejected"] == []
    pulled = rows_of(await pull(auth_client), "tasks")
    assert pulled[0]["start_time"] == "18:30:00"
    assert pulled[0]["calendar"] is None


async def test_a_device_cant_push_calendar_events(auth_client: AsyncClient) -> None:
    row = {
        "id": new_id(),
        "calendar_id": "primary",
        "event_id": "abc",
        "title": "Made up",
        "all_day": False,
        "starts_at": at(0),
        "ends_at": at(60),
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    }

    result = await push(
        auth_client,
        change("calendar_events", row),
        change("calendar_events", row | {"deleted_at": at(5)}),  # nor a tombstone
    )

    assert result["accepted"] == []
    assert len(result["rejected"]) == 2
    assert "Only the laptop" in result["rejected"][0]["reason"]
    async with get_sessionmaker()() as session:
        assert (await session.scalars(select(CalendarEvent))).first() is None


async def test_the_laptops_calendar_events_reach_devices(auth_client: AsyncClient) -> None:
    async with get_sessionmaker()() as session:
        session.add(timed_event())
        session.add(
            CalendarEvent(
                **syncable(
                    calendar_id="primary",
                    event_id="holiday",
                    title="Holiday",
                    all_day=True,
                    start_date=date(2026, 12, 25),
                    end_date=date(2026, 12, 26),
                    origin_device="laptop",
                )
            )
        )
        await session.commit()

    events = rows_of(await pull(auth_client), "calendar_events")

    assert {e["title"] for e in events} == {"Dentist", "Holiday"}
    holiday = next(e for e in events if e["all_day"])
    assert (holiday["start_date"], holiday["end_date"], holiday["starts_at"]) == (
        "2026-12-25",
        "2026-12-26",
        None,
    )


async def test_a_device_cant_set_a_tasks_calendar_link(auth_client: AsyncClient) -> None:
    row = task_row(due_date=DAY, start_time="09:00:00")
    await push(auth_client, change("tasks", row))
    link = {"event_id": "g123", "etag": '"1"', "synced_at": at(1)}
    async with get_sessionmaker()() as session:
        await session.execute(
            update(Task).where(Task.id == uuid.UUID(row["id"])).values(calendar=link)
        )
        await session.commit()

    # The phone renames the task and echoes (or invents) a calendar link: the laptop's stays.
    edit = row | {"title": "Scales, slowly", "updated_at": at(2)}
    result = await push(auth_client, change("tasks", edit | {"calendar": {"event_id": "fake"}}))

    assert result["rejected"] == []
    task = await stored_task(row["id"])
    assert (task.title, task.calendar) == ("Scales, slowly", link)


# ---------------------------------------------------------------- task times


async def test_a_time_needs_a_day(auth_client: AsyncClient) -> None:
    result = await push(auth_client, change("tasks", task_row(start_time="18:30:00")))

    assert result["accepted"] == []
    assert "needs a day" in result["rejected"][0]["reason"]


async def test_a_repeating_task_can_have_a_time(auth_client: AsyncClient) -> None:
    row = task_row(starts_on=DAY, rrule="FREQ=WEEKLY;BYDAY=MO,WE", start_time="07:15:42")

    result = await push(auth_client, change("tasks", row))

    assert result["rejected"] == []
    start_time = (await stored_task(row["id"])).start_time
    assert start_time is not None and start_time.isoformat() == "07:15:00"  # to the minute


async def test_the_api_takes_a_time_and_checks_it(auth_client: AsyncClient) -> None:
    task_id = new_id()
    created = await auth_client.post(
        "/api/tasks", json={"id": task_id, "title": "Call", "due_date": DAY, "start_time": "10:00"}
    )
    assert created.status_code == 201, created.text
    assert created.json()["start_time"] == "10:00:00"

    # Dropping the day while keeping the time is refused; dropping both is fine.
    cleared = await auth_client.patch(f"/api/tasks/{task_id}", json={"due_date": None})
    assert cleared.status_code == 422, cleared.text
    both = await auth_client.patch(
        f"/api/tasks/{task_id}", json={"due_date": None, "start_time": None}
    )
    assert both.status_code == 200, both.text
    assert both.json()["start_time"] is None


async def test_the_database_refuses_a_time_without_a_day(session: AsyncSession) -> None:
    task = Task(**syncable(title="Floating", start_time=datetime(2026, 1, 1, 9).time()))

    assert await refused(session, task)


# ---------------------------------------------------------------- calendar tables


async def test_an_event_is_either_timed_or_all_day(session: AsyncSession) -> None:
    assert await refused(session, timed_event(start_date=date(2026, 12, 23)))
    assert await refused(session, timed_event(all_day=True))
    start = datetime(2026, 12, 23, 18, tzinfo=UTC)
    assert await refused(session, timed_event(starts_at=start, ends_at=start - timedelta(1)))
    session.add(timed_event())
    await session.flush()


async def test_an_all_day_events_end_is_after_its_start(session: AsyncSession) -> None:
    same_day = CalendarEvent(
        **syncable(
            calendar_id="primary",
            event_id="x",
            title="Zero days",
            all_day=True,
            start_date=date(2026, 12, 25),
            end_date=date(2026, 12, 25),
            origin_device="laptop",
        )
    )

    assert await refused(session, same_day)


async def test_calendar_event_ids_are_stable_per_occurrence() -> None:
    first = calendar_event_id("primary", "weekly-run", "2026-12-23T18:00:00Z")

    assert first == calendar_event_id("primary", "weekly-run", "2026-12-23T18:00:00Z")
    assert first != calendar_event_id("primary", "weekly-run", "2026-12-30T18:00:00Z")
    assert first != calendar_event_id("work", "weekly-run", "2026-12-23T18:00:00Z")


async def test_calendar_sync_defaults(session: AsyncSession) -> None:
    session.add(CalendarSync(calendar_id="primary", name="Shash"))
    await session.flush()
    row = await session.get(CalendarSync, "primary")
    assert row is not None
    await session.refresh(row)

    assert (row.read, row.is_spark, row.sync_token) == (False, False, None)


async def test_calendar_events_get_a_server_seq(session: AsyncSession) -> None:
    event = timed_event()
    session.add(event)
    await session.flush()

    assert event.server_seq > 0


# ---------------------------------------------------------------- goal plan metadata


GOAL = uuid.uuid4()


def test_a_goal_needs_an_outcome_a_timeframe_and_hours() -> None:
    goal = GoalMeta.model_validate(
        {"outcome": "Play three songs", "weeks": 13, "weekly_minutes": 240, "processed": True}
    )

    assert (goal.plan_version, goal.assumed, goal.starts_on) == (1, [], None)
    with pytest.raises(ValidationError):
        GoalMeta.model_validate({"outcome": "Play", "weeks": 0, "weekly_minutes": 240})
    with pytest.raises(ValidationError):
        GoalMeta.model_validate({"weeks": 13, "weekly_minutes": 240})


def test_a_finished_goal_isnt_paused() -> None:
    with pytest.raises(ValidationError, match="finished goal"):
        GoalMeta.model_validate(
            {
                "outcome": "Play",
                "weeks": 13,
                "weekly_minutes": 240,
                "paused_at": at(0),
                "finished_at": at(5),
            }
        )


def test_a_milestones_period_is_in_order() -> None:
    fields = {"goal_id": GOAL, "plan_version": 1, "period_start": "2027-01-01"}

    assert MilestoneMeta.model_validate(fields | {"period_end": "2027-01-31"})
    with pytest.raises(ValidationError):
        MilestoneMeta.model_validate(fields | {"period_end": "2026-12-31"})


@pytest.mark.parametrize(
    ("fields", "ok"),
    [
        ({"kind": "action", "rrule": "FREQ=WEEKLY;BYDAY=MO"}, True),
        ({"kind": "action", "task_id": str(uuid.uuid4())}, True),
        ({"kind": "action"}, False),
        ({"kind": "action", "rrule": "FREQ=DAILY", "metric_id": str(uuid.uuid4())}, False),
        (
            {
                "kind": "metric",
                "metric_id": str(uuid.uuid4()),
                "target": {"value": 1800, "per": "day"},
                "previous_target": None,
            },
            True,
        ),
        ({"kind": "metric", "metric_id": str(uuid.uuid4())}, False),
        (
            {
                "kind": "metric",
                "metric_id": str(uuid.uuid4()),
                "target": {"value": 1800, "per": "day"},
                "rrule": "FREQ=DAILY",
            },
            False,
        ),
    ],
)
def test_a_target_fits_its_kind(fields: dict[str, Any], ok: bool) -> None:
    base = {"goal_id": GOAL, "plan_version": 1, "est_minutes": 90}
    if ok:
        TargetMeta.model_validate(base | fields)
    else:
        with pytest.raises(ValidationError):
            TargetMeta.model_validate(base | fields)
