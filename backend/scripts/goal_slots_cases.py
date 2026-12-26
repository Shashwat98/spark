"""Write frontend/src/lib/goalSlots.cases.json: the placement cases both sides pass (P3-13).

The worlds are written here; the expected slots come from `app.services.goal_slots`, are read
by eye when they change (`git diff`), and are checked by meaning in `tests/test_goal_slots.py`.
Each case names its time zone: the Python takes it as an argument, `goalSlots.test.ts` sets
`process.env.TZ`. The last cases are made-up busy weeks from a fixed seed, to catch the two
sides drifting where nobody thought to look.

Run from backend/: uv run python scripts/goal_slots_cases.py
"""

import json
import random
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from app.services.goal_slots import place_slots

OUT = Path(__file__).resolve().parents[2] / "frontend/src/lib/goalSlots.cases.json"

MONDAY = "2026-12-28"
NOW = "2026-12-28T09:00:00.000Z"
WINDOW = {
    "weekdays": {"start": "18:00", "end": "22:00"},
    "weekends": {"start": "10:00", "end": "18:00"},
}
EVERY_EVENING = {
    "weekdays": {"start": "18:00", "end": "22:00"},
    "weekends": {"start": "18:00", "end": "22:00"},
}
WEEK = [(date(2026, 12, 28) + timedelta(days=n)).isoformat() for n in range(7)]

Row = dict[str, Any]


def action(n: str, minutes: int, days: str, **extra: Any) -> Row:
    rule = "FREQ=DAILY" if days == "DAILY" else f"FREQ=WEEKLY;BYDAY={days}"
    return {"id": n, "kind": "action", "minutes": minutes, "rrule": rule} | extra


def once(n: str, minutes: int, days: list[str] | None = None, **extra: Any) -> Row:
    return {"id": n, "kind": "once", "minutes": minutes, "days": days or WEEK} | extra


def event(starts: str, ends: str, **extra: Any) -> Row:
    row = {"starts_at": starts, "ends_at": ends, "all_day": False, "busy": True}
    return row | {"deleted_at": None} | extra


def task(start_time: str | None, minutes: int | None = 60, **extra: Any) -> Row:
    return {
        "status": "open",
        "deleted_at": None,
        "goal_id": None,
        "due_date": None,
        "starts_on": None,
        "rrule": None,
        "est_minutes": minutes,
        "start_time": start_time,
    } | extra


def world(name: str, items: list[Row], **extra: Any) -> Row:
    return {
        "name": name,
        "tz": "UTC",
        "now": NOW,
        "window": WINDOW,
        "gap": 15,
        "items": items,
        "events": [],
        "tasks": [],
    } | extra


def made_up(seed: int) -> Row:
    rng = random.Random(seed)
    stamp = datetime(2026, 12, 28, tzinfo=UTC)
    events = []
    for _ in range(rng.randint(8, 30)):
        starts = stamp + timedelta(days=rng.randrange(14), minutes=5 * rng.randrange(110, 280))
        ends = starts + timedelta(minutes=5 * rng.randint(3, 40))
        events.append(event(starts.isoformat(), ends.isoformat()))
    codes = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
    items = [
        action(
            f"a{n}",
            5 * rng.randint(3, 18),
            ",".join(d for d in codes if d in rng.sample(codes, rng.randint(1, 5))) or "MO",
        )
        for n in range(rng.randint(1, 5))
    ] + [once(f"o{n}", 5 * rng.randint(2, 24)) for n in range(rng.randint(0, 4))]
    tasks = [
        task(
            f"{rng.randint(10, 21):02d}:{rng.choice([0, 20, 30]):02d}:00",
            rng.choice([None, 25, 60]),
            starts_on=MONDAY,
            rrule=f"FREQ=WEEKLY;BYDAY={rng.choice(codes)}",
            goal_id=rng.choice([None, "other"]),
        )
        for _ in range(rng.randint(0, 4))
    ]
    return world(
        f"a made-up busy week, {seed}",
        items,
        events=events,
        tasks=tasks,
        gap=rng.choice([0, 15, 20]),
        tz=rng.choice(["UTC", "Asia/Kolkata", "America/New_York"]),
        window=rng.choice([WINDOW, EVERY_EVENING]),
    )


def moved(day: str | None, start: str | None, minutes: int | None) -> Row:
    return {"skip": False, "day": day, "start_time": start, "est_minutes": minutes}


def worlds() -> list[Row]:
    mwf = "MO,WE,FR"
    monday_dinner = event("2026-12-28T18:00:00Z", "2026-12-28T22:00:00Z")
    return [
        world("an empty week: the plan's days, as early as the window", [action("a", 45, mwf)]),
        world(
            "two actions on the same days follow each other, with the gap",
            [action("a", 45, mwf), action("b", 30, mwf)],
        ),
        world("no gap", [action("a", 45, mwf), action("b", 30, mwf)], gap=0),
        world(
            "the time moves for an event on one of the days",
            [action("a", 45, mwf)],
            events=[event("2026-12-30T18:30:00Z", "2026-12-30T19:00:00Z")],
        ),
        world(
            "an event in the second week counts too",
            [action("a", 45, mwf)],
            events=[event("2027-01-06T18:00:00Z", "2027-01-06T19:00:00Z")],
        ),
        world(
            "an event after two weeks doesn't",
            [action("a", 45, mwf)],
            events=[event("2027-01-13T18:00:00Z", "2027-01-13T19:00:00Z")],
        ),
        world(
            "a full day: its session moves to a free day, apart from the others",
            [action("a", 45, mwf)],
            events=[monday_dinner],
        ),
        world(
            "all-day, free, deleted and finished events don't count",
            [action("a", 45, mwf)],
            now="2026-12-28T20:00:00.000Z",
            events=[
                monday_dinner | {"busy": False},
                monday_dinner | {"deleted_at": NOW},
                {"starts_at": None, "ends_at": None, "all_day": True, "busy": True},
                event("2026-12-28T18:00:00Z", "2026-12-28T19:00:00Z"),
            ],
        ),
        world(
            "around another goal's slot and a timed task",
            [action("a", 60, "TU,TH")],
            tasks=[
                task("18:00:00", 60, starts_on=MONDAY, rrule="FREQ=WEEKLY;BYDAY=TU", goal_id="g"),
                task("19:30:00", None, due_date="2026-12-31"),
                task("18:00:00", 240, due_date="2026-12-31", status="done"),
                task(None, 240, due_date="2026-12-31"),
            ],
        ),
        world(
            "around a repeating task where it really is this week",
            [action("a", 60, "MO,TU,WE")],
            tasks=[
                task(
                    "18:00:00",
                    60,
                    starts_on=MONDAY,
                    rrule="FREQ=WEEKLY;BYDAY=MO,TU",
                    exceptions={
                        "2026-12-28": moved("2026-12-30", "19:00", 90),
                        "2026-12-29": moved(None, None, None) | {"skip": True},
                        "2027-01-04": moved("2027-01-04", None, None),
                    },
                ),
                task(
                    None,
                    None,
                    starts_on=MONDAY,
                    rrule="FREQ=DAILY",
                    exceptions={"2026-12-29": moved("2026-12-29", "18:00", 30)},
                ),
            ],
        ),
        world(
            "one-offs spread over the week",
            [once("a", 60), once("b", 60), once("c", 60)],
        ),
        world(
            "a one-off keeps clear of the weekly slots and of hours gone by",
            [once("o", 30, [MONDAY]), action("a", 45, "MO")],
            now="2026-12-28T18:20:00.000Z",
        ),
        world(
            "what the person set stays, and the rest goes around it",
            [action("a", 60, "MO"), action("b", 60, "MO", start_time="18:30")],
        ),
        world(
            "a set time is kept even over an event and outside the window",
            [
                action("a", 60, "MO", start_time="07:10"),
                once("o", 30, [WEEK[1]], start_time="18:00"),
            ],
            events=[event("2026-12-29T18:00:00Z", "2026-12-29T19:00:00Z")],
        ),
        world(
            "what doesn't fit stays untimed",
            [action("long", 300, mwf), once("o", 45), action("daily", 20, "DAILY")],
        ),
        world(
            "every day fits when all days share an evening",
            [action("daily", 20, "DAILY"), action("a", 45, mwf)],
            window=EVERY_EVENING,
        ),
        world(
            "weekdays only: a Saturday session comes into the week",
            [action("a", 45, "TU,TH,SA")],
            window={"weekdays": WINDOW["weekdays"], "weekends": None},
        ),
        world("no free window: nothing is placed", [action("a", 45, mwf)], window=None),
        world(
            "every second week keeps its interval",
            [
                {
                    "id": "a",
                    "kind": "action",
                    "minutes": 45,
                    "rrule": "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO",
                },
                {"id": "b", "kind": "action", "minutes": 45, "rrule": "FREQ=WEEKLY"},
            ],
            events=[monday_dinner],
        ),
        world(
            "the window is local: an event at 13:00 UTC is 18:30 in Kolkata",
            [action("a", 45, mwf)],
            tz="Asia/Kolkata",
            events=[event("2026-12-28T13:00:00Z", "2026-12-28T14:00:00Z")],
        ),
        world(
            "an event past midnight is on both local days",
            [action("a", 45, "MO")],
            tz="America/New_York",
            window={"weekdays": {"start": "00:00", "end": "03:00"}, "weekends": None},
            events=[event("2027-01-04T03:00:00Z", "2027-01-04T06:10:00Z")],
        ),
        *(made_up(n) for n in range(1, 13)),
    ]


def solve(w: Row) -> Row:
    return place_slots(
        w["items"],
        window=w["window"],
        gap=w["gap"],
        now=datetime.fromisoformat(w["now"]),
        events=w["events"],
        tasks=w["tasks"],
        tz=ZoneInfo(w["tz"]),
    )


def build_cases() -> dict[str, Any]:
    return {
        "_about": "Written by backend/scripts/goal_slots_cases.py; don't edit by hand (P3-13).",
        "place": [w | {"expect": solve(w)} for w in worlds()],
    }


def render(cases: dict[str, Any]) -> str:
    return json.dumps(cases, indent=1, ensure_ascii=False) + "\n"


def main() -> None:
    OUT.write_text(render(build_cases()), encoding="utf-8", newline="\n")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
