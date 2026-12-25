"""A goal's numbers (P3-03): the shared cases run against SQL, and `GET /goals/{id}/fit`.

The device runs the same cases from Dexie (`frontend/src/lib/goalStats.test.ts`)."""

import importlib.util
import json
import uuid
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Any, cast

import pytest
from httpx import AsyncClient
from sqlalchemy import Table, insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_sessionmaker
from app.models import Area, CalendarEvent, Event, Metric, Node, Setting, Task, Tracker
from app.stats import goals as stats

ROOT = Path(__file__).resolve().parents[2]
CASES_FILE = ROOT / "frontend/src/lib/goalStats.cases.json"
_spec = importlib.util.spec_from_file_location(
    "goal_stats_cases", ROOT / "backend/scripts/goal_stats_cases.py"
)
assert _spec and _spec.loader
goal_stats_cases = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(goal_stats_cases)

CASES: dict[str, Any] = json.loads(CASES_FILE.read_text(encoding="utf-8"))
MODELS = {
    "areas": Area,
    "trackers": Tracker,
    "metrics": Metric,
    "nodes": Node,
    "tasks": Task,
    "events": Event,
    "calendar_events": CalendarEvent,
}  # in the order foreign keys need


def _value(python_type: type | None, value: Any) -> Any:
    if value is None or python_type is None or not isinstance(value, str):
        return value
    if python_type is datetime:
        return datetime.fromisoformat(value)
    if python_type is date:
        return date.fromisoformat(value)
    if python_type is time:
        return time.fromisoformat(value)
    if python_type is uuid.UUID:
        return uuid.UUID(value)
    return value


def _python_type(column: Any) -> type | None:
    try:
        return column.type.python_type  # type: ignore[no-any-return]
    except NotImplementedError:  # jsonb, arrays
        return None


async def load_world(session: AsyncSession) -> None:
    for table, model in MODELS.items():
        sql_table = cast(Table, model.__table__)
        columns = {c.name: c for c in sql_table.columns}
        rows = [
            {name: _value(_python_type(columns[name]), v) for name, v in row.items()}
            for row in CASES["rows"][table]
        ]
        if rows:
            await session.execute(insert(sql_table), rows)
    await session.flush()


async def set_week_minutes(session: AsyncSession, minutes: int | None) -> None:
    row = await session.get(Setting, "goal_week_minutes")
    if row is not None:
        await session.delete(row)
    if minutes is not None:
        session.add(Setting(key="goal_week_minutes", value=minutes))
    await session.flush()


async def set_free_window(session: AsyncSession, window: dict[str, Any] | None) -> None:
    row = await session.get(Setting, "goal_free_window")
    if row is not None:
        await session.delete(row)
    if window is not None:
        session.add(Setting(key="goal_free_window", value=window))
    await session.flush()


# ---------------------------------------------------------------- the shared cases


def test_the_cases_file_is_up_to_date() -> None:
    written = CASES_FILE.read_text(encoding="utf-8")
    assert written == goal_stats_cases.render(goal_stats_cases.build_cases()), (
        "Run `uv run python scripts/goal_stats_cases.py` from backend/ and check the diff."
    )


@pytest.mark.parametrize("case", CASES["week"], ids=lambda c: c["name"])
async def test_week(session: AsyncSession, case: dict[str, Any]) -> None:
    await load_world(session)
    found = await stats.week(
        session, uuid.UUID(case["goal_id"]), date.fromisoformat(case["week_start"]), tz=UTC
    )
    items = found.pop("items")
    assert found == case["expect"]
    # The items (P3-09) are the week broken down per target: their sums are the totals.
    for key in ("planned_minutes", "done_minutes", "things", "things_done"):
        assert sum(i[key] for i in items) == found[key], key
    assert all(i["things"] > 0 for i in items)


@pytest.mark.parametrize("case", CASES["fit"], ids=lambda c: c["name"])
async def test_fit(session: AsyncSession, case: dict[str, Any]) -> None:
    await load_world(session)
    await set_week_minutes(session, case["week_minutes"])
    await set_free_window(session, case["free_window"])
    found = await stats.fit(
        session, uuid.UUID(case["goal_id"]), date.fromisoformat(case["week_start"]), tz=UTC
    )
    assert found == case["expect"]


# ---------------------------------------------------------------- the pure parts


def test_plan_minutes_count_what_repeats() -> None:
    target = {"value": 1, "per": "day"}
    assert (
        stats.plan_minutes(
            [
                {"kind": "action", "est_minutes": 90},
                {"kind": "metric", "est_minutes": 60, "target": target},
                {"kind": "metric", "est_minutes": 30, "target": target | {"direction": "at_most"}},
                {"kind": "once", "est_minutes": 45},
            ]
        )
        == 150
    )


@pytest.mark.parametrize(
    ("stats_in", "line"),
    [
        (
            {"week_number": 2, "weeks": 13, "things": 5, "things_done": 3},
            "Week 2 of 13 · 3 of 5 this week",
        ),
        ({"week_number": 3, "weeks": 8, "things": 0, "things_done": 0}, "Week 3 of 8"),
        (
            {"week_number": 15, "weeks": 13, "things": 2, "things_done": 0},
            "Week 15 · 0 of 2 this week",
        ),
        ({"week_number": None, "weeks": 13, "things": 0, "things_done": 0}, None),
    ],
)
def test_status_line(stats_in: dict[str, Any], line: str | None) -> None:
    assert stats.status_line(stats_in) == line


# ---------------------------------------------------------------- the API


async def test_fit_endpoint(auth_client: AsyncClient) -> None:
    async with get_sessionmaker()() as session:
        await load_world(session)
        await set_week_minutes(session, 300)
        await session.commit()
    goal_id = goal_stats_cases.G.GOAL

    response = await auth_client.get(f"/api/goals/{goal_id}/fit", params={"week": "2027-01-06"})

    assert response.status_code == 200
    body = response.json()
    assert body["fit"] | {"busy_minutes": None} == {
        "planned_minutes": 210,
        "goal_minutes": 300,
        "over_minutes": 0,
        "all_goals_minutes": 330,
        "week_minutes": 300,
        "all_goals_over_minutes": 30,
        "busy_minutes": None,  # depends on the laptop's time zone; the cases check it in UTC
    }
    assert body["week"]["week_start"] == "2027-01-04"
    assert body["week"]["week_number"] == 2
    assert body["week"]["line"] is not None


async def test_fit_of_something_that_isnt_a_goal(auth_client: AsyncClient) -> None:
    response = await auth_client.get(f"/api/goals/{uuid.uuid4()}/fit")

    assert response.status_code == 404


async def test_fit_needs_auth(client: AsyncClient) -> None:
    assert (await client.get(f"/api/goals/{uuid.uuid4()}/fit")).status_code == 401


async def test_overlapping_busy_time_counts_once_in_the_free_window(session: AsyncSession) -> None:
    """Two events overlapping inside the window take their union (P3-11, D-098d); the twin
    is in goalStats.test.ts with the same numbers."""
    from app.schemas.settings import FreeWindow

    def event(n: int, starts: str, ends: str) -> CalendarEvent:
        return CalendarEvent(
            id=uuid.UUID(int=n),
            calendar_id="primary",
            event_id=f"e{n}",
            title="Busy",
            all_day=False,
            starts_at=datetime.fromisoformat(starts),
            ends_at=datetime.fromisoformat(ends),
            busy=True,
            created_at=datetime(2027, 1, 1, tzinfo=UTC),
            updated_at=datetime(2027, 1, 1, tzinfo=UTC),
            origin_device="laptop",
        )

    session.add_all(
        [
            event(1, "2027-01-04T18:30:00+00:00", "2027-01-04T19:30:00+00:00"),
            event(2, "2027-01-04T19:00:00+00:00", "2027-01-04T20:00:00+00:00"),  # overlaps 1
            event(3, "2027-01-04T21:30:00+00:00", "2027-01-04T23:00:00+00:00"),  # past the end
        ]
    )
    await session.flush()
    window = FreeWindow.model_validate({"weekdays": {"start": "18:00", "end": "22:00"}})
    # 5 x 240 = 1200; Monday loses 18:30-20:00 (90) and 21:30-22:00 (30)
    assert await stats.free_minutes(session, date(2027, 1, 4), window, tz=UTC) == 1080
