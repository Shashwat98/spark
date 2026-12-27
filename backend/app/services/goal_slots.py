"""Real times in the week for a plan's actions (P3-13, D-109, D-113). Placement is code, never
the LLM.

`place_slots` is pure and is the twin of `placeSlots` in `frontend/src/lib/goalSlots.ts`, where
Start and Weekly adjust run (offline, on the device). Both pass `goalSlots.cases.json`, written
by `scripts/goal_slots_cases.py`. Change this first, regenerate the cases, then the TypeScript.

The rules (D-113):

- A slot sits inside the free window, on a quarter of an hour, with `gap` minutes between it
  and any busy event, timed task or other slot. All-day and "free" events don't count.
- A weekly action has one time for all its days (a task has one `start_time`). The time is
  the earliest at which the plan's own days are all free; failing that, the one that moves the
  fewest sessions. A moved session goes to the free day furthest from the others, never two
  sessions on one day.
- A weekday is free at a time when it's free in both of the next two weeks (14 days from
  today); one-time events after that don't stop a weekly slot.
- A one-off goes on the least loaded of its days, as early as it fits, and not before now.
- What the person set stays where they put it, and the rest goes around it.
- What doesn't fit gets no slot.
"""

from collections import defaultdict
from datetime import date, datetime, time, timedelta, tzinfo
from typing import Any

from app.models import Task
from app.services import tasks as task_rules

STEP = 15  # minutes: slots start on the quarter
HORIZON = 14  # days looked at for events
DEFAULT_MINUTES = 30  # a task without a length, as in Google (P3-12)
DAY = 24 * 60
CODES = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")

Row = dict[str, Any]


def minutes_of(clock: str) -> int:
    """ "18:30" or "18:30:00" as minutes from midnight."""
    hours, minutes = clock.split(":")[:2]
    return int(hours) * 60 + int(minutes)


def clock_of(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def rule_days(rule: str) -> list[int]:
    """A plan rule's weekdays, 0 for Monday. Every day for FREQ=DAILY; Monday when a weekly
    rule names none (as `per_week` counts it)."""
    parts = dict(p.split("=", 1) for p in rule.split(";"))
    if parts["FREQ"] == "DAILY":
        return list(range(7))
    return sorted(CODES.index(d) for d in parts.get("BYDAY", "MO").split(","))


def with_days(rule: str, days: list[int]) -> str:
    """The rule on these weekdays, keeping its interval; unchanged when they're its own."""
    parts = dict(p.split("=", 1) for p in rule.split(";"))
    if parts["FREQ"] == "DAILY" or ("BYDAY" in parts and sorted(days) == rule_days(rule)):
        return rule
    every = f"INTERVAL={parts['INTERVAL']};" if "INTERVAL" in parts else ""
    return f"FREQ=WEEKLY;{every}BYDAY=" + ",".join(CODES[d] for d in sorted(days))


class _Board:
    """What's taken, day by day, in local minutes."""

    def __init__(self, window: Row | None, gap: int) -> None:
        self.window = window or {}
        self.gap = gap
        self.taken: dict[date, list[tuple[int, int]]] = defaultdict(list)
        self.load: dict[date, int] = defaultdict(int)  # goal minutes, for spreading

    def take(self, day: date, start: int, length: int, *, goal: bool) -> None:
        end = start + length
        self.taken[day].append((start, min(end, DAY)))
        if end > DAY:
            self.taken[day + timedelta(days=1)].append((0, end - DAY))
        if goal:
            self.load[day] += length

    def fits(self, day: date, start: int, length: int) -> bool:
        stretch = self.window.get("weekends" if day.weekday() >= 5 else "weekdays")
        if not stretch:
            return False
        end = start + length
        if start < minutes_of(stretch["start"]) or end > minutes_of(stretch["end"]):
            return False
        return all(b >= end + self.gap or e <= start - self.gap for b, e in self.taken[day])


def _apart(a: int, b: int) -> int:
    """Days between two weekdays, the short way round."""
    return min((a - b) % 7, (b - a) % 7)


def _weekly(board: _Board, item: Row, days: list[date]) -> Row | None:
    planned = rule_days(item["rrule"])
    best: tuple[int, int, list[int]] | None = None  # moved, start, free weekdays
    for start in range(0, DAY, STEP):
        free = [
            w
            for w in range(7)
            if all(board.fits(d, start, item["minutes"]) for d in days if d.weekday() == w)
        ]
        if len(free) < len(planned):
            continue
        moved = len([w for w in planned if w not in free])
        if best is None or moved < best[0]:
            best = (moved, start, free)
        if moved == 0:
            break
    if best is None:
        return None
    _, start, free = best
    chosen = [w for w in planned if w in free]
    for lost in [w for w in planned if w not in free]:
        chosen.append(
            min(
                (w for w in free if w not in chosen),
                key=lambda w: (
                    -min((_apart(w, c) for c in chosen), default=7),
                    sum(board.load[d] for d in days if d.weekday() == w),
                    _apart(w, lost),
                    w,
                ),
            )
        )
    return {"start_time": clock_of(start), "rrule": with_days(item["rrule"], chosen)}


def _once(board: _Board, item: Row, today: date, clock: int) -> Row | None:
    best: tuple[int, date, int] | None = None  # load, day, start
    for text in item["days"]:
        day = date.fromisoformat(text)
        for start in range(0, DAY, STEP):
            if day == today and start < clock:
                continue
            if board.fits(day, start, item["minutes"]):
                found = (board.load[day], day, start)
                if best is None or found < best:
                    best = found
                break
    if best is None:
        return None
    return {"start_time": clock_of(best[2]), "due_date": best[1].isoformat()}


def place_slots(
    items: list[Row],
    *,
    window: Row | None,
    gap: int,
    now: datetime,
    events: list[Row],
    tasks: list[Row],
    tz: tzinfo,
) -> dict[str, Any]:
    """Slots by item id, and the ids that got none, in order.

    An item is {"id", "kind", "minutes" (each time)} with "rrule" (an `action`) or "days"
    (a `once`: the days it may go on), and "start_time" when the person set it (a `once` is then
    on the first of its days). `events` and `tasks` are rows as the device holds them.
    """
    local = now.astimezone(tz)
    today = local.date()
    clock = local.hour * 60 + local.minute + (1 if local.second or local.microsecond else 0)
    days = [today + timedelta(days=n) for n in range(HORIZON)]
    board = _Board(window, gap)

    for event in events:
        if event.get("deleted_at") or event.get("busy") is False or event.get("all_day"):
            continue
        starts = datetime.fromisoformat(event["starts_at"]).astimezone(tz)
        ends = datetime.fromisoformat(event["ends_at"]).astimezone(tz)
        if ends <= local:
            continue
        for day in days:
            if not starts.date() <= day <= ends.date():
                continue
            first = starts.hour * 60 + starts.minute if day == starts.date() else 0
            last = DAY
            if day == ends.date():
                last = ends.hour * 60 + ends.minute + (1 if ends.second else 0)
            if last > first:
                board.take(day, first, last - first, goal=False)

    for row in tasks:
        if row.get("deleted_at") or row.get("status") != "open":
            continue
        goal = row.get("goal_id") is not None
        clock_time = row.get("start_time")
        if not row.get("rrule") or not row.get("starts_on"):
            if clock_time and row.get("due_date"):
                length = row.get("est_minutes") or DEFAULT_MINUTES
                day = date.fromisoformat(row["due_date"])
                board.take(day, minutes_of(clock_time), length, goal=goal)
            continue
        repeating = Task(
            rrule=row["rrule"],
            starts_on=date.fromisoformat(row["starts_on"]),
            start_time=time.fromisoformat(clock_time) if clock_time else None,
            est_minutes=row.get("est_minutes"),
            exceptions=row.get("exceptions"),
        )
        for day in days:
            for found in task_rules.occurrences_on(repeating, day):
                if found.start_time is not None:
                    start = found.start_time.hour * 60 + found.start_time.minute
                    board.take(day, start, found.minutes or DEFAULT_MINUTES, goal=goal)

    slots: dict[str, Row] = {}

    def keep(item: Row, slot: Row) -> None:
        slots[item["id"]] = slot
        start = minutes_of(slot["start_time"])
        if item["kind"] == "action":
            on = rule_days(slot["rrule"])
            for day in days:
                if day.weekday() in on:
                    board.take(day, start, item["minutes"], goal=True)
        else:
            day = date.fromisoformat(slot["due_date"])
            board.take(day, start, item["minutes"], goal=True)

    for item in items:
        if item.get("start_time"):
            where = (
                {"rrule": item["rrule"]}
                if item["kind"] == "action"
                else {"due_date": item["days"][0]}
            )
            keep(item, {"start_time": item["start_time"]} | where)

    rest = [(n, i) for n, i in enumerate(items) if not i.get("start_time")]
    # The hardest to place go first: most sessions, then longest; one-offs fit in around them.
    weekly = [(n, i) for n, i in rest if i["kind"] == "action"]
    weekly.sort(key=lambda p: (-len(rule_days(p[1]["rrule"])), -p[1]["minutes"], p[0]))
    single = [(n, i) for n, i in rest if i["kind"] == "once"]
    single.sort(key=lambda p: (len(p[1]["days"]), -p[1]["minutes"], p[0]))
    for _, item in weekly:
        if slot := _weekly(board, item, days):
            keep(item, slot)
    for _, item in single:
        if slot := _once(board, item, today, clock):
            keep(item, slot)
    return {"slots": slots, "untimed": [i["id"] for i in items if i["id"] not in slots]}


def fewer_days(current: list[str], wanted: list[str]) -> list[str]:
    """A lighter week's days for an action that has a time: only days it already has (it's
    shortened, never moved onto a day that may be taken), as many as asked for at most."""
    kept = [d for d in current if d in wanted]
    spare = [d for d in current if d not in kept]
    kept += spare[: max(0, min(len(wanted), len(current)) - len(kept))]
    return [d for d in CODES if d in kept]
