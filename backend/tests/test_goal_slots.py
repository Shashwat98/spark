"""Time slots for a plan (P3-13, D-113): the shared placement cases, and what they mean.

`frontend/src/lib/goalSlots.test.ts` runs the same cases on the device's side."""

import importlib.util
import json
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from app.models import Node
from app.services import goal_adjust
from app.services.goal_slots import DEFAULT_MINUTES, fewer_days, minutes_of, rule_days, with_days

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "goal_slots_cases", ROOT / "backend/scripts/goal_slots_cases.py"
)
assert _spec and _spec.loader
slot_cases = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(slot_cases)

CASES_FILE = ROOT / "frontend/src/lib/goalSlots.cases.json"
CASES: list[dict[str, Any]] = json.loads(CASES_FILE.read_text(encoding="utf-8"))["place"]
by_name = pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])


def test_the_cases_file_is_up_to_date() -> None:
    assert CASES_FILE.read_text(encoding="utf-8") == slot_cases.render(slot_cases.build_cases()), (
        "Run `uv run python scripts/goal_slots_cases.py` from backend/ and check the diff."
    )


def _slots(case: dict[str, Any]) -> list[tuple[dict[str, Any], date, int]]:
    """Every placed block in the next two weeks: its item, day and start."""
    today = datetime.fromisoformat(case["now"]).astimezone(ZoneInfo(case["tz"])).date()
    out = []
    for item in case["items"]:
        slot = case["expect"]["slots"].get(item["id"])
        if slot is None:
            continue
        for n in range(14):
            day = today + timedelta(days=n)
            if (
                day.weekday() in rule_days(slot["rrule"])
                if "rrule" in slot
                else slot["due_date"] == day.isoformat()
            ):
                out.append((item, day, minutes_of(slot["start_time"])))
    return out


@by_name
def test_placed_slots_are_free_time(case: dict[str, Any]) -> None:
    """Inside the window, clear of events by the gap (checked against the events themselves,
    not the placer's own bookkeeping), and clear of each other."""
    tz = ZoneInfo(case["tz"])
    gap = timedelta(minutes=case["gap"])
    now = datetime.fromisoformat(case["now"])
    blocks = _slots(case)
    for item, day, start in blocks:
        if item.get("start_time"):
            continue  # the person's own choice
        side = case["window"]["weekends" if day.weekday() >= 5 else "weekdays"]
        assert minutes_of(side["start"]) <= start
        assert start + item["minutes"] <= minutes_of(side["end"])
        begins = datetime(day.year, day.month, day.day, start // 60, start % 60, tzinfo=tz)
        ends = begins + timedelta(minutes=item["minutes"])
        for event in case["events"]:
            if event["all_day"] or not event["busy"] or event["deleted_at"]:
                continue
            first, last = (datetime.fromisoformat(event[k]) for k in ("starts_at", "ends_at"))
            assert last <= now or first >= ends + gap or last <= begins - gap
        for task in case["tasks"]:
            if task["status"] != "open" or not task["start_time"]:
                continue
            on = (
                day.weekday() in rule_days(task["rrule"])
                if task["rrule"]
                else task["due_date"] == day.isoformat()
            )
            at = minutes_of(task["start_time"])
            length = (task["est_minutes"] or DEFAULT_MINUTES) + case["gap"]
            assert not on or at >= start + item["minutes"] + case["gap"] or at + length <= start
    for n, (one, day, start) in enumerate(blocks):
        for other, other_day, other_start in blocks[n + 1 :]:
            if day != other_day or (one.get("start_time") and other.get("start_time")):
                continue
            assert (
                start + one["minutes"] + case["gap"] <= other_start
                or other_start + other["minutes"] + case["gap"] <= start
            )


@by_name
def test_an_action_keeps_its_number_of_days(case: dict[str, Any]) -> None:
    for item in case["items"]:
        slot = case["expect"]["slots"].get(item["id"])
        if slot and "rrule" in slot:
            assert len(rule_days(slot["rrule"])) == len(rule_days(item["rrule"]))
    placed = set(case["expect"]["slots"])
    assert placed | set(case["expect"]["untimed"]) == {i["id"] for i in case["items"]}


def test_days_in_a_rule() -> None:
    assert with_days("FREQ=WEEKLY;BYDAY=WE,MO", [0, 2]) == "FREQ=WEEKLY;BYDAY=WE,MO"  # untouched
    assert with_days("FREQ=WEEKLY;BYDAY=MO", [6]) == "FREQ=WEEKLY;BYDAY=SU"
    assert with_days("FREQ=WEEKLY", [0]) == "FREQ=WEEKLY;BYDAY=MO"
    assert with_days("FREQ=DAILY", list(range(7))) == "FREQ=DAILY"


def test_a_lighter_week_uses_only_the_days_the_slot_has() -> None:
    days = ["MO", "WE", "FR"]
    assert fewer_days(days, ["MO", "FR"]) == ["MO", "FR"]
    assert fewer_days(days, ["TU", "FR"]) == ["MO", "FR"]  # Tuesday may be taken
    assert fewer_days(days, ["TU", "TH", "SA", "SU"]) == days  # never more days


def test_lighten_shortens_a_slot_instead_of_moving_it() -> None:
    def weekly(**slot: Any) -> dict[str, goal_adjust.Weekly]:
        meta = {"kind": "action", "rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR", "est_minutes": 135}
        node = Node(type="target", title="Run", metadata_=meta | slot)
        node.id = uuid.uuid4()
        return {"W1": goal_adjust.Weekly(node, None)}

    out = [{"target": "W1", "days": ["TU", "TH"], "minutes_each": 45}]
    timed, _, _ = goal_adjust.lighter(weekly(start_time="19:00"), out, 90)
    assert timed[0]["metadata"]["rrule"] == "FREQ=WEEKLY;BYDAY=MO,WE"
    untimed, _, _ = goal_adjust.lighter(weekly(), out, 90)
    assert untimed[0]["metadata"]["rrule"] == "FREQ=WEEKLY;BYDAY=TU,TH"
