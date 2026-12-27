"""Write frontend/src/lib/goalStats.cases.json: a goal's numbers, the cases both sides pass
(P3-03, D-101).

The world (rows) is built here: plans are started, paused and finished by the goal engine
(`app.services.goals`), so their rows are the real ones. The expected numbers are written
by hand below, with the sums beside them, because the laptop's side is SQL and needs a
database; `tests/test_goal_stats.py` loads the world into Postgres and `goalStats.test.ts`
into Dexie, and both must give these numbers.

Days are UTC days: both tests run in UTC.

Run from backend/: uv run python scripts/goal_stats_cases.py
"""

import copy
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`
sys.path.insert(0, str(Path(__file__).resolve().parent))  # scripts/, for goal_cases

import goal_cases
from goal_cases import uid

from app.services import goals

OUT = Path(__file__).resolve().parents[2] / "frontend/src/lib/goalStats.cases.json"

STAMP = "2026-12-20T09:00:00.000Z"
WEEK_1, WEEK_2, WEEK_3 = "2026-12-28", "2027-01-04", "2027-01-11"  # Mondays
WEEK_4 = "2027-01-18"

# Goal A is goal_cases' guitar plan; the rest are written here.
G = goal_cases
GOAL_B, B_RUN, B_KM = uid(100), uid(101), uid(102)
GOAL_C, C_READ = uid(110), uid(111)
GOAL_D, D_STRETCH, D_SCREEN = uid(120), uid(121), uid(122)
GOAL_E, E_COOK = uid(130), uid(131)
TRACKER, DISTANCE, SCREEN = uid(200), uid(201), uid(202)

# Every column a row of each table has, with its default (the sync columns come apart).
COLUMNS: dict[str, dict[str, Any]] = {
    "areas": {
        "name": None,
        "colour": None,
        "icon": None,
        "gamified": True,
        "sort_order": None,
        "archived_at": None,
    },
    "trackers": {
        "area_id": None,
        "name": None,
        "description": None,
        "cadence": "daily",
        "cadence_days": None,
        "sort_order": None,
        "archived_at": None,
    },
    "metrics": {
        "tracker_id": None,
        "name": None,
        "type": None,
        "unit": None,
        "options": None,
        "target": None,
        "version": 1,
        "supersedes": None,
        "sort_order": None,
        "archived_at": None,
    },
    "nodes": {
        "type": None,
        "title": None,
        "body": None,
        "metadata": {},
        "area_id": None,
        "private": False,
        "source_url": None,
        "status": "active",
    },
    "tasks": {
        "title": None,
        "notes": None,
        "area_id": None,
        "goal_id": None,
        "due_date": None,
        "starts_on": None,
        "rrule": None,
        "exceptions": None,
        "est_minutes": None,
        "start_time": None,
        "calendar": None,
        "status": "open",
    },
    "events": {
        "ts": None,
        "kind": None,
        "metric_id": None,
        "node_id": None,
        "task_id": None,
        "value_num": None,
        "value_text": None,
        "payload": {},
    },
    "calendar_events": {
        "calendar_id": "primary",
        "event_id": None,
        "title": None,
        "all_day": False,
        "starts_at": None,
        "ends_at": None,
        "start_date": None,
        "end_date": None,
        "busy": True,
        "spark_task_id": None,
    },
}


class World:
    """The rows of every table, as a device would hold them after sync."""

    def __init__(self) -> None:
        self.tables: dict[str, dict[str, dict[str, Any]]] = {t: {} for t in COLUMNS}

    def put(self, table: str, row: dict[str, Any]) -> dict[str, Any]:
        columns = COLUMNS[table]
        full = {
            "id": row["id"],
            "created_at": STAMP,
            "updated_at": row.get("updated_at", STAMP),
            "deleted_at": row.get("deleted_at"),
            "origin_device": "cases",
        } | {k: copy.deepcopy(row.get(k, v)) for k, v in columns.items()}
        self.tables[table][row["id"]] = full
        return full

    def apply(self, ops: list[dict[str, Any]]) -> None:
        """Apply the engine's writes to nodes, tasks and metrics (the numbers don't read
        edges or plan events)."""
        for op in ops:
            if op["table"] not in ("nodes", "tasks", "metrics"):
                continue
            if op["create"]:
                self.put(op["table"], {"id": op["id"]} | op["set"])
            else:
                self.tables[op["table"]][op["id"]].update(copy.deepcopy(op["set"]))

    def plan(self, goal_id: str) -> dict[str, Any]:
        """A goal's plan, as `loadPlan` reads it on the device."""
        nodes = self.tables["nodes"].values()
        parts = [n for n in nodes if n["metadata"].get("goal_id") == goal_id]
        return {
            "goal": self.tables["nodes"][goal_id],
            "milestones": [n for n in parts if n["type"] == "milestone"],
            "targets": [n for n in parts if n["type"] == "target"],
            "metrics": list(self.tables["metrics"].values()),
            "tasks": list(self.tables["tasks"].values()),
        }

    def rows(self) -> dict[str, list[dict[str, Any]]]:
        return {t: list(rows.values()) for t, rows in self.tables.items()}


def draft(
    goal_id: str, title: str, weeks: int, weekly: int, targets: list[tuple[str, str, Any]]
) -> dict[str, Any]:
    return {
        "goal": {
            "id": goal_id,
            "title": title,
            "area_id": G.AREA,
            "metadata": {"outcome": title, "weeks": weeks, "weekly_minutes": weekly},
        },
        "milestones": [],
        "targets": [
            {"id": tid, "title": t, "metadata": {"goal_id": goal_id, "plan_version": 1} | meta}
            for tid, t, meta in targets
        ],
    }


def log(n: int, metric_id: str, ts: str, value: float, **extra: Any) -> dict[str, Any]:
    return {
        "id": uid(500 + n),
        "ts": ts,
        "kind": "metric_log",
        "metric_id": metric_id,
        "value_num": value,
    } | extra


def done(n: int, task_id: str, occurrence: str | None, **extra: Any) -> dict[str, Any]:
    return {
        "id": uid(600 + n),
        "ts": f"{occurrence or WEEK_1}T19:00:00.000Z",
        "kind": "task_done",
        "task_id": task_id,
        "payload": {"occurrence_date": occurrence} if occurrence else {},
    } | extra


def busy(n: int, starts: str | None, ends: str | None, **extra: Any) -> dict[str, Any]:
    return {
        "id": uid(700 + n),
        "event_id": f"event{n}",
        "title": f"Event {n}",
        "starts_at": starts,
        "ends_at": ends,
    } | extra


def build_world() -> World:
    w = World()
    fresh = G.guitar()
    w.put("areas", {"id": G.AREA, "name": "Music"})
    w.put("trackers", {"id": TRACKER, "area_id": G.AREA, "name": "Practice"})
    for metric in fresh["metrics"]:
        w.put("metrics", metric | {"tracker_id": TRACKER, "name": f"Metric {metric['type']}"})
    w.put("metrics", {"id": DISTANCE, "tracker_id": TRACKER, "name": "Distance", "type": "number"})
    w.put("metrics", {"id": SCREEN, "tracker_id": TRACKER, "name": "Screen", "type": "duration"})
    w.put(
        "tasks",
        {"id": G.OLD_TASK, "title": "Restring the guitar", "due_date": "2026-12-30"},
    )
    for node in [fresh["goal"], *fresh["milestones"], *fresh["targets"]]:
        w.put("nodes", node)

    # A: the guitar plan, started on Monday of week 1 and running.
    w.apply(goals.start(w.plan(G.GOAL), today=WEEK_1, now=f"{WEEK_1}T09:00:00.000Z"))
    w.tables["tasks"][goals.task_id_for(G.T3)]["status"] = "done"  # "Pick the three songs"

    # B: running, started in week 1, paused on Wednesday of week 2.
    b = draft(
        GOAL_B,
        "Run 5 km",
        8,
        180,
        [
            (
                B_RUN,
                "Run",
                {"kind": "action", "rrule": "FREQ=WEEKLY;BYDAY=TU,TH,SA", "est_minutes": 120},
            ),
            (
                B_KM,
                "Distance",
                {
                    "kind": "metric",
                    "metric_id": DISTANCE,
                    "target": {"value": 15, "per": "week", "direction": "at_least"},
                    "est_minutes": 60,
                },
            ),
        ],
    )
    b["metrics"] = list(w.tables["metrics"].values())
    w.apply(goals.build(b, status="active"))
    w.apply(goals.start(w.plan(GOAL_B), today=WEEK_1, now=f"{WEEK_1}T09:00:00.000Z"))
    w.apply(goals.pause(w.plan(GOAL_B), now="2027-01-06T12:00:00.000Z"))

    # C: the laptop's proposal, not started.
    c = draft(
        GOAL_C,
        "Read twelve books",
        26,
        180,
        [(C_READ, "Read", {"kind": "action", "rrule": "FREQ=DAILY", "est_minutes": 210})],
    )
    w.apply(goals.build(c, status="suggested"))

    # D: started in week 1 and finished on its Wednesday. Its limit isn't time given.
    d = draft(
        GOAL_D,
        "Stretch every day",
        4,
        60,
        [
            (D_STRETCH, "Stretch", {"kind": "action", "rrule": "FREQ=DAILY", "est_minutes": 70}),
            (
                D_SCREEN,
                "Screen time",
                {
                    "kind": "metric",
                    "metric_id": SCREEN,
                    "target": {"value": 7200, "per": "day", "direction": "at_most"},
                    "est_minutes": 30,
                },
            ),
        ],
    )
    d["metrics"] = list(w.tables["metrics"].values())
    w.apply(goals.build(d, status="active"))
    w.apply(goals.start(w.plan(GOAL_D), today=WEEK_1, now=f"{WEEK_1}T09:00:00.000Z"))
    w.apply(goals.finish(w.plan(GOAL_D), now="2026-12-30T12:00:00.000Z"))

    # E: started on Monday of week 2.
    e = draft(
        GOAL_E,
        "Cook at home",
        12,
        120,
        [
            (
                E_COOK,
                "Cook",
                {"kind": "action", "rrule": "FREQ=WEEKLY;BYDAY=SA,SU", "est_minutes": 120},
            )
        ],
    )
    w.apply(goals.build(e, status="active"))
    w.apply(goals.start(w.plan(GOAL_E), today=WEEK_2, now=f"{WEEK_2}T09:00:00.000Z"))

    # E's one-day changes (P3-14): in weeks 3 and 4, Saturday the 16th went to Tuesday the
    # 19th for 45 minutes, Sunday the 17th was skipped, and Saturday the 23rd came forward to
    # Wednesday the 13th. The 14th isn't one of its days, so that entry does nothing.
    moved = {"skip": False, "day": None, "start_time": None, "est_minutes": None}
    w.tables["tasks"][goals.task_id_for(E_COOK)]["exceptions"] = {
        "2027-01-14": moved | {"day": "2027-01-15"},
        "2027-01-16": moved | {"day": "2027-01-19", "est_minutes": 45},
        "2027-01-17": moved | {"skip": True},
        "2027-01-23": moved | {"day": "2027-01-13"},
    }

    scales = goals.task_id_for(G.T1)
    run, stretch, cook = (goals.task_id_for(t) for t in (B_RUN, D_STRETCH, E_COOK))
    events = [
        # A's practice minutes: a day's value is its latest log.
        log(1, G.METRIC, "2026-12-28T12:00:00.000Z", 1200),
        log(2, G.METRIC, "2026-12-29T10:00:00.000Z", 600),
        log(3, G.METRIC, "2026-12-29T18:00:00.000Z", 2400),
        log(4, G.METRIC, "2026-12-30T12:00:00.000Z", 3600),
        log(5, G.METRIC, "2026-12-31T12:00:00.000Z", 3600, payload={"status": "proposed"}),
        log(6, G.METRIC, "2027-01-01T12:00:00.000Z", 900, deleted_at=STAMP),
        log(7, G.METRIC, "2027-01-04T12:00:00.000Z", 1800),
        # B's distance, a week target.
        log(8, DISTANCE, "2027-01-02T12:00:00.000Z", 15),
        log(9, DISTANCE, "2027-01-04T12:00:00.000Z", 2),
        log(10, DISTANCE, "2027-01-05T08:00:00.000Z", 1),
        log(11, DISTANCE, "2027-01-05T20:00:00.000Z", 3),
        log(12, DISTANCE, "2027-01-08T12:00:00.000Z", 5),  # after the pause
        # D's screen time: a limit, never hours.
        log(13, SCREEN, "2026-12-28T12:00:00.000Z", 3600),
        done(1, scales, "2026-12-28"),
        done(2, scales, "2027-01-01"),
        done(3, scales, "2026-12-30", deleted_at=STAMP),
        done(4, scales, "2027-01-06"),
        done(5, goals.task_id_for(G.T3), None),
        done(6, run, "2026-12-31"),
        done(7, run, "2027-01-05"),
        done(8, stretch, "2026-12-28"),
        done(9, stretch, "2026-12-29"),
        done(10, cook, "2027-01-10"),
        done(11, cook, "2027-01-23"),  # done on the 13th, named by its own day
    ]
    for event in events:
        w.put("events", event)
    for event in [
        busy(1, "2027-01-05T09:00:00.000Z", "2027-01-05T17:00:00.000Z"),
        busy(2, "2027-01-06T10:00:00.000Z", "2027-01-06T11:00:00.000Z", busy=False),
        busy(3, None, None, all_day=True, start_date="2027-01-07", end_date="2027-01-08"),
        busy(4, "2027-01-03T22:00:00.000Z", "2027-01-04T02:00:00.000Z"),
        busy(5, "2027-01-10T23:00:00.000Z", "2027-01-11T01:00:00.000Z"),
        busy(6, "2027-01-08T09:00:00.000Z", "2027-01-08T10:00:00.000Z", deleted_at=STAMP),
    ]:
        w.put("calendar_events", event)
    return w


def week(
    name: str,
    goal: str,
    start: str,
    *,
    number: int | None,
    weeks: int,
    days: int,
    planned: int,
    done: int,
    things: int,
    things_done: int,
    line: str | None,
) -> dict[str, Any]:
    return {
        "name": name,
        "goal_id": goal,
        "week_start": start,
        "expect": {
            "week_number": number,
            "weeks": weeks,
            "days": days,
            "planned_minutes": planned,
            "done_minutes": done,
            "things": things,
            "things_done": things_done,
            "line": line,
        },
    }


def fit(
    name: str,
    goal: str,
    start: str,
    week_minutes: int | None,
    *,
    planned: int,
    goal_minutes: int,
    all_goals: int,
    busy: int,
    free_window: dict[str, Any] | None = None,
    free: int | None = None,
) -> dict[str, Any]:
    """`week_minutes` is the typed total; with a free window, the week's total is `free`."""
    total = free if free_window is not None else week_minutes
    return {
        "name": name,
        "goal_id": goal,
        "week_start": start,
        "week_minutes": week_minutes,
        "free_window": free_window,
        "expect": {
            "planned_minutes": planned,
            "goal_minutes": goal_minutes,
            "over_minutes": max(0, planned - goal_minutes),
            "all_goals_minutes": all_goals,
            "week_minutes": total,
            "all_goals_over_minutes": None if total is None else max(0, all_goals - total),
            "busy_minutes": busy,
        },
    }


# The expected numbers, by hand. Minutes; "things" are occurrences, one-offs and metric days.
WEEKS = [
    # Cook on Wednesday (60, done; the 23rd's) and the skipped Sunday (60): the Saturday that
    # left counts next week.
    week(
        "a day moved away, one skipped, and one moved in",
        GOAL_E,
        WEEK_3,
        number=2,
        weeks=12,
        days=7,
        planned=60 + 60,
        done=60,
        things=2,
        things_done=1,
        line="Week 2 of 12 · 1 of 2 this week",
    ),
    # The 16th's on Tuesday (45) and Sunday the 24th (60); the 23rd was last week.
    week(
        "the week a moved day lands in",
        GOAL_E,
        WEEK_4,
        number=3,
        weeks=12,
        days=7,
        planned=45 + 60,
        done=0,
        things=2,
        things_done=0,
        line="Week 3 of 12 · 0 of 2 this week",
    ),
    # Scales Mon/Wed/Fri 3 × 30 (2 done) + practice 120 (logged 20 + 30 + 30 capped = 80;
    # 2 days met of 7) + "Pick the three songs" 30 (done) + the guitar's restring 20 (open).
    week(
        "a running goal's first week",
        G.GOAL,
        WEEK_1,
        number=1,
        weeks=13,
        days=7,
        planned=90 + 120 + 30 + 20,
        done=60 + 80 + 30,
        things=3 + 7 + 1 + 1,
        things_done=2 + 2 + 1,
        line="Week 1 of 13 · 5 of 12 this week",
    ),
    # Scales 3 × 30 (Wed done) + practice 120 (30 logged Monday, met).
    week(
        "its second week: one-offs belong to the week they're due",
        G.GOAL,
        WEEK_2,
        number=2,
        weeks=13,
        days=7,
        planned=90 + 120,
        done=30 + 30,
        things=3 + 7,
        things_done=1 + 1,
        line="Week 2 of 13 · 2 of 10 this week",
    ),
    # Runs Tue/Thu/Sat 3 × 40 (Thu done) + 15 km a week, 60 min (15 logged Saturday).
    week(
        "a week target reached",
        GOAL_B,
        WEEK_1,
        number=1,
        weeks=8,
        days=7,
        planned=120 + 60,
        done=40 + 60,
        things=3 + 1,
        things_done=1 + 1,
        line="Week 1 of 8 · 2 of 4 this week",
    ),
    # Paused Wednesday: Mon–Wed count. One run (Tue, done) 40; distance 60 × 3/7 → 26, and
    # 2 + 3 km (Tuesday's latest) of 15 × 3/7 = 6.43 km → 26 × 0.78 → 20.
    week(
        "a week with the goal paused midway",
        GOAL_B,
        WEEK_2,
        number=2,
        weeks=8,
        days=3,
        planned=40 + 26,
        done=40 + 20,
        things=1 + 1,
        things_done=1 + 0,
        line="Week 2 of 8 · 1 of 2 this week",
    ),
    week(
        "a week the goal is paused throughout",
        GOAL_B,
        WEEK_3,
        number=3,
        weeks=8,
        days=0,
        planned=0,
        done=0,
        things=0,
        things_done=0,
        line="Week 3 of 8",
    ),
    week(
        "a proposal has no weeks yet",
        GOAL_C,
        WEEK_2,
        number=None,
        weeks=26,
        days=0,
        planned=0,
        done=0,
        things=0,
        things_done=0,
        line=None,
    ),
    # Finished Wednesday: stretch Mon–Wed 3 × 10 (Mon, Tue done); the screen limit is no hours.
    week(
        "a goal finished midweek",
        GOAL_D,
        WEEK_1,
        number=1,
        weeks=4,
        days=3,
        planned=30,
        done=20,
        things=3,
        things_done=2,
        line="Week 1 of 4 · 2 of 3 this week",
    ),
    week(
        "the week before a plan starts",
        GOAL_E,
        WEEK_1,
        number=None,
        weeks=12,
        days=0,
        planned=0,
        done=0,
        things=0,
        things_done=0,
        line=None,
    ),
    # Cook Sat/Sun 2 × 60 (Sun done).
    week(
        "a plan's first week",
        GOAL_E,
        WEEK_2,
        number=1,
        weeks=12,
        days=7,
        planned=120,
        done=60,
        things=2,
        things_done=1,
        line="Week 1 of 12 · 1 of 2 this week",
    ),
]

# Running goals: A (210 a week: scales 90 + practice 120) and E (cook 120). B is paused,
# C not started and D finished. Busy: week 1 has 2 h of an event crossing into week 2;
# week 2 has 8 h + those 2 h + 1 h crossing out (free, all-day and deleted ones don't count).
FITS = [
    fit(
        "a running goal that fits",
        G.GOAL,
        WEEK_1,
        360,
        planned=210,
        goal_minutes=300,
        all_goals=210 + 120,
        busy=120,
    ),
    fit(
        "all goals pass the week total",
        G.GOAL,
        WEEK_2,
        300,
        planned=210,
        goal_minutes=300,
        all_goals=330,
        busy=660,
    ),
    fit(
        "a proposal over its own hours, with the goals running",
        GOAL_C,
        WEEK_2,
        480,
        planned=210,
        goal_minutes=180,
        all_goals=210 + 330,
        busy=660,
    ),
    fit(
        "no week total asked yet",
        GOAL_B,
        WEEK_2,
        None,
        planned=180,
        goal_minutes=180,
        all_goals=180 + 330,
        busy=660,
    ),
    fit(
        "a limit isn't hours",
        GOAL_D,
        WEEK_1,
        360,
        planned=70,
        goal_minutes=60,
        all_goals=70 + 330,
        busy=120,
    ),
    # The free window (P3-11, D-098d) replaces the typed 300: weekdays 09:00-12:00 (5 x 180)
    # and weekends 22:00-23:30 (2 x 90) make 1080. Busy inside it: Tuesday's 09:00-17:00
    # takes 180 and Sunday's 23:00 event 30 (the free event, the all-day one, the deleted one
    # and Monday's 00:00-02:00 don't), so 1080 - 210 = 870.
    fit(
        "a free window minus the busy time inside it",
        G.GOAL,
        WEEK_2,
        300,
        planned=210,
        goal_minutes=300,
        all_goals=330,
        busy=660,
        free_window={
            "weekdays": {"start": "09:00", "end": "12:00"},
            "weekends": {"start": "22:00", "end": "23:30"},
        },
        free=870,
    ),
    fit(
        "weekends only",
        G.GOAL,
        WEEK_1,
        None,
        planned=210,
        goal_minutes=300,
        all_goals=330,
        busy=120,
        free_window={"weekdays": None, "weekends": {"start": "10:00", "end": "12:00"}},
        free=240,
    ),
]


def build_cases() -> dict[str, Any]:
    return {
        "_about": "Written by backend/scripts/goal_stats_cases.py; don't edit by hand (P3-03).",
        "tz": "UTC",
        "rows": build_world().rows(),
        "week": WEEKS,
        "fit": FITS,
    }


def render(cases: dict[str, Any]) -> str:
    return json.dumps(cases, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    OUT.write_text(render(build_cases()), encoding="utf-8", newline="\n")  # LF on Windows too
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
