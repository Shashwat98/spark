"""Repeat rules: the cases shared with the frontend (D-044, P1-15).

The phone expands repeat rules itself (frontend/src/lib/recurrence.ts) so Today works
offline. Both sides are checked against one fixture, so they can't drift apart: this test
holds the fixture to `occurs_on`, and the frontend's holds its own expansion to it.
"""

import json
from datetime import date, time, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from app.models import Task
from app.services.tasks import occurrences_on, occurs_on

REPO = Path(__file__).resolve().parents[2]
CASES_FILE = REPO / "frontend" / "src" / "lib" / "recurrence.cases.json"
FIXTURE: dict[str, Any] = json.loads(CASES_FILE.read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", FIXTURE["cases"], ids=lambda case: case["name"])
def test_occurrences_match_the_shared_cases(case: dict[str, Any]) -> None:
    task = SimpleNamespace(rrule=case["rrule"], starts_on=date.fromisoformat(case["starts_on"]))
    day, last = date.fromisoformat(FIXTURE["from"]), date.fromisoformat(FIXTURE["to"])
    found = []
    while day <= last:
        if occurs_on(task, day):  # type: ignore[arg-type]
            found.append(day.isoformat())
        day += timedelta(days=1)

    assert found == case["dates"]


@pytest.mark.parametrize("case", FIXTURE["changed"], ids=lambda case: case["name"])
def test_changed_days_match_the_shared_cases(case: dict[str, Any]) -> None:
    """One-day changes (P3-14, D-114): each day's occurrences as [original day, time, minutes]."""
    row = case["task"]
    task = Task(
        rrule=row["rrule"],
        starts_on=date.fromisoformat(row["starts_on"]),
        start_time=time.fromisoformat(row["start_time"]) if row["start_time"] else None,
        est_minutes=row["est_minutes"],
        exceptions=row["exceptions"],
    )
    found = {
        day: [
            [
                o.original.isoformat(),
                o.start_time.strftime("%H:%M") if o.start_time else None,
                o.minutes,
            ]
            for o in occurrences_on(task, date.fromisoformat(day))
        ]
        for day in case["days"]
    }
    assert found == case["days"]
