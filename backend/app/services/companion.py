"""Today's companion note (P2-23, SCREENS §2.2, D-089): facts from SQL, words from the model.

- **Facts** are computed here, never by the model: for the device's day (laptop time),
  each tracker logged this week with yesterday's and today's values and how many days this
  week it was logged; tasks done today and yesterday (with today's titles); notes, ideas
  and papers added this week; how many journal entries were written. Only what happened:
  no gaps, no targets, nothing unlogged. No private text (journal, quick logs, text
  metrics), and nothing marked private.
- **The note** (`settings` key `companion_note`) is one per day: written at the first ask
  of the day, and again only when the facts changed and the last one is 2+ hours old.
- **The guard** (`check_note`): one or two short sentences, no guilt words, and every
  number in it must be one of the facts' numbers. The model narrates; it never counts.
"""

import hashlib
import json
import re
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from typing import Any

from dateutil.tz import tzlocal
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Event, Job, Metric, Node, Setting, Task, Tracker

KEY = "companion_note"
REFRESH_AFTER = timedelta(hours=2)
MAX_CHARS = 180
MAX_TITLES = 3

# Words a companion never uses about someone's days (SCREENS §2.2, CLAUDE.md): guilt, and
# the quiet pressure of what's still to do.
GUILT = re.compile(
    r"\b(miss(ed|ing)?|behind|streaks?|only|fail(ed|ing|ure)?|should|must|didn'?t|"
    r"forgot|lazy|slack(ed|ing)?|broke|broken|overdue|late|catch(ing)? up|disappoint\w*|"
    r"yet|so far|soon|need(s)? to|try to|get back|logged|lower|worse|less|drop(ped)?|dip(ped)?)\b",
    re.IGNORECASE,
)
_UNITS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen"
).split()
_TENS = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
_WORD_NUMBER = re.compile(
    r"\b(?:("
    + "|".join(_TENS)
    + r")(?:[- ]("
    + "|".join(_UNITS[1:10])
    + r"))?|("
    + "|".join(_UNITS)
    + r"))\b",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?|½")


def word_numbers(text: str) -> list[float]:
    """Numbers written as words: "three", "forty-five", "twenty one"."""
    out = []
    for tens, unit, alone in _WORD_NUMBER.findall(text):
        if tens:
            out.append(float(_TENS[tens.lower()] + (_UNITS.index(unit.lower()) if unit else 0)))
        else:
            out.append(float(_UNITS.index(alone.lower())))
    return out


def _minutes(seconds: float) -> str:
    minutes = round(seconds / 60)
    if minutes < 60:
        return f"{minutes} min"
    h, m = divmod(minutes, 60)
    return f"{h} h {m} min" if m else f"{h} h"


def _number(value: float) -> str:
    return f"{value:g}"


def display(metric: Metric, value_num: float | None, value_text: str | None) -> str | None:
    """A value as people say it; None for what the note leaves out (text, a "no")."""
    if metric.type == "duration" and value_num is not None:
        return _minutes(value_num)
    if metric.type == "number" and value_num is not None:
        return " ".join(p for p in (_number(value_num), metric.unit) if p)
    if metric.type == "scale" and value_num is not None:
        return f"{_number(value_num)} of 5"
    if metric.type == "boolean":
        return "done" if value_num == 1 else None
    if metric.type == "choice" and value_text:
        return value_text
    return None  # text metrics are the person's own words: not for the note


def day_bounds(day: date, tz: tzinfo) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time(0), tzinfo=tz)
    return start.astimezone(UTC), (start + timedelta(days=1)).astimezone(UTC)


async def facts(session: AsyncSession, day: date, tz: tzinfo | None = None) -> dict[str, Any]:
    """What happened, for the note: computed here, never by the model."""
    tz = tz or tzlocal()
    week_start = day - timedelta(days=day.weekday())
    since, _ = day_bounds(week_start, tz)
    yesterday_start, today_start = (
        day_bounds(day - timedelta(days=1), tz)[0],
        day_bounds(day, tz)[0],
    )
    _, today_end = day_bounds(day, tz)

    rows = await session.execute(
        select(Event, Metric, Tracker)
        .join(Metric, Metric.id == Event.metric_id)
        .join(Tracker, Tracker.id == Metric.tracker_id)
        .where(
            Event.kind == "metric_log",
            Event.deleted_at.is_(None),
            Event.payload["status"].astext.is_distinct_from("proposed"),
            Event.ts >= since,
            Event.ts < today_end,
            Tracker.deleted_at.is_(None),
        )
        .order_by(Event.ts)
    )
    trackers: dict[str, dict[str, Any]] = {}
    for event, metric, tracker in rows:
        entry = trackers.setdefault(
            tracker.name, {"tracker": tracker.name, "days": set(), "today": {}, "yesterday": {}}
        )
        entry["days"].add(event.ts.astimezone(tz).date())
        shown = display(metric, event.value_num, event.value_text)
        if shown is None:
            continue
        label = metric.name if metric.name != tracker.name else tracker.name
        if event.ts >= today_start:
            entry["today"][label] = shown  # the day's latest log, as on Today
        elif event.ts >= yesterday_start:
            entry["yesterday"][label] = shown
    logged = [
        {
            "tracker": e["tracker"],
            "days_logged_this_week": len(e["days"]),
            **({"today": e["today"]} if e["today"] else {}),
            **({"yesterday": e["yesterday"]} if e["yesterday"] else {}),
        }
        for e in trackers.values()
    ]

    done = await session.execute(
        select(Event.ts, Task.title)
        .join(Task, Task.id == Event.task_id)
        .where(
            Event.kind == "task_done",
            Event.deleted_at.is_(None),
            Event.ts >= yesterday_start,
            Event.ts < today_end,
        )
        .order_by(Event.ts)
    )
    today_titles: list[str] = []
    done_yesterday = 0
    for ts, title in done:
        if ts >= today_start:
            today_titles.append(title)
        else:
            done_yesterday += 1

    added = await session.scalar(
        select(func.count())
        .select_from(Node)
        .where(
            Node.deleted_at.is_(None),
            Node.status == "active",
            Node.private.is_(False),
            Node.type.in_(("note", "idea", "source")),
            Node.created_at >= since,
            Node.created_at < today_end,
        )
    )
    journal = await session.scalar(
        select(func.count())
        .select_from(Node)
        .where(
            Node.deleted_at.is_(None),
            Node.type == "journal_entry",
            Node.created_at >= since,
            Node.created_at < today_end,
        )
    )
    out: dict[str, Any] = {"weekday": day.strftime("%A")}
    if logged:
        out["logged_this_week"] = logged
    if today_titles:
        out["tasks_done_today"] = {"count": len(today_titles), "titles": today_titles[:MAX_TITLES]}
    if done_yesterday:
        out["tasks_done_yesterday"] = done_yesterday
    if added:
        out["brain_items_added_this_week"] = added
    if journal:
        out["journal_entries_this_week"] = journal
    return out


def has_news(found: dict[str, Any]) -> bool:
    return any(k != "weekday" for k in found)


def _values(values: dict[str, str]) -> str:
    return ", ".join(f"{label} {value}" for label, value in values.items())


def facts_text(found: dict[str, Any]) -> str:
    """The facts as plain lines for the model, today and yesterday kept apart, so it can't
    mix them up. Only lines with something in them: nothing is said about what didn't happen."""
    logged = found.get("logged_this_week", [])
    today = [_values(t["today"]) for t in logged if t.get("today")]
    yesterday = [_values(t["yesterday"]) for t in logged if t.get("yesterday")]
    lines = [f"It's {found['weekday']}."]
    if today:
        lines.append("Today: " + "; ".join(today) + ".")
    if done := found.get("tasks_done_today"):
        lines.append("Finished today: " + "; ".join(done["titles"]) + ".")
    if yesterday:
        lines.append("Yesterday: " + "; ".join(yesterday) + ".")
    if n := found.get("tasks_done_yesterday"):
        lines.append(f"Tasks finished yesterday: {n}.")
    if logged:
        days = ", ".join(f"{t['tracker']} on {t['days_logged_this_week']}" for t in logged)
        lines.append(f"Days with something this week, per tracker: {days}.")
    if n := found.get("brain_items_added_this_week"):
        lines.append(f"Notes and ideas added this week: {n}.")
    if n := found.get("journal_entries_this_week"):
        lines.append(f"Journal entries this week: {n}.")
    return "\n".join(lines)


def fingerprint(found: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(found, sort_keys=True).encode()).hexdigest()[:16]


def allowed_numbers(found: dict[str, Any]) -> set[float]:
    """Every number the facts hold, as written anywhere in them."""
    numbers: set[float] = set()

    def walk(value: Any) -> None:
        if isinstance(value, bool):
            return
        if isinstance(value, int | float):
            numbers.add(float(value))
        elif isinstance(value, str):
            numbers.update(_as_number(m) for m in _NUMBER.findall(value))
        elif isinstance(value, dict):
            for v in value.values():
                walk(v)
        elif isinstance(value, list):
            for v in value:
                walk(v)

    walk(found)
    return numbers


def _as_number(text: str) -> float:
    return 0.5 if text == "½" else float(text.replace(",", "."))


def check_note(text: str, allowed: set[float]) -> str:
    """The note, tidied, or ValueError saying what's wrong (the model is told, once)."""
    note = " ".join(text.split()).strip().strip('"“”')
    if not note:
        raise ValueError("write one short line")
    if len(note) > MAX_CHARS:
        raise ValueError(f"keep it under {MAX_CHARS} characters")
    if len(re.findall(r"[.!?](\s|$)", note)) > 2:
        raise ValueError("one or two short sentences at most")
    if bad := GUILT.search(note):
        raise ValueError(f"never say “{bad.group(0)}”: the note is about what happened, kindly")
    said = [_as_number(m) for m in _NUMBER.findall(note)]
    said += word_numbers(note)
    stray = [n for n in said if n not in allowed and n not in (0.0, 1.0)]
    if stray:
        raise ValueError(f"use only numbers from the facts; {stray[0]:g} isn't one")
    return note


# ---------------------------------------------------------------- the stored note


async def stored(session: AsyncSession) -> dict[str, Any] | None:
    row = await session.get(Setting, KEY)
    return row.value if row is not None and isinstance(row.value, dict) else None


def fresh(note: dict[str, Any] | None, day: date, sha: str, now: datetime) -> bool:
    """Today's note still stands: same facts, or written less than 2 hours ago."""
    if not note or note.get("day") != day.isoformat():
        return False
    if note.get("facts") == sha:
        return True
    return now - datetime.fromisoformat(note["at"]) < REFRESH_AFTER


async def gave_up(session: AsyncSession, job_input: dict[str, str], now: datetime) -> bool:
    """A note for the same day and facts failed its checks within the last 2 hours: keep the
    canned line rather than asking the model again on every open."""
    found = await session.scalar(
        select(Job.id)
        .where(
            Job.kind == "companion_note",
            Job.input == job_input,
            Job.status.in_(("failed", "parked")),
            Job.created_at > now - REFRESH_AFTER,
        )
        .limit(1)
    )
    return found is not None


async def save(
    session: AsyncSession, day: date, text: str, sha: str, prompt: dict[str, Any]
) -> dict[str, Any]:
    value = {
        "day": day.isoformat(),
        "text": text,
        "facts": sha,
        "at": datetime.now(UTC).isoformat(),
        **prompt,
    }
    row = await session.get(Setting, KEY)
    if row is None:
        session.add(Setting(key=KEY, value=value))
    else:
        row.value = value
    await session.flush()
    return value
