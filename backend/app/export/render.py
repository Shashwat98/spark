"""Pure rendering for the export: rows in, file contents out (ARCHITECTURE §11).

Markdown gets YAML front matter, written as JSON scalars and flow collections (valid YAML,
so no YAML library is needed). CSVs are UTF-8 with a BOM, so Excel shows non-ASCII text
correctly, and use the laptop's time zone for the date and time columns.
"""

import csv
import io
import json
import math
import re
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from typing import Any

from app.models import Area, Event, Metric, Node, Task, Tracker

# Characters Windows refuses in file names, plus control characters.
_UNSAFE_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL"} | {
    f"{p}{n}" for p in ("COM", "LPT") for n in "123456789"
}
MAX_NAME_LENGTH = 80
# A cell starting with one of these is read as a formula by spreadsheet apps.
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def file_stem(text: str, fallback: str) -> str:
    """A readable file name for `text`, safe on Windows, Android and Linux."""
    name = _UNSAFE_NAME.sub(" ", text)
    name = re.sub(r"\s+", " ", name).strip().rstrip(". ")
    name = name[:MAX_NAME_LENGTH].rstrip(". ")
    if not name or name.upper() in _RESERVED_NAMES:
        return fallback
    return name


class StemAllocator:
    """Hands out unique file stems in one folder, case-insensitively (Windows and macOS
    file systems are). A clash gets the row's short id appended."""

    def __init__(self) -> None:
        self._taken: set[str] = set()

    def take(self, text: str, row_id: Any) -> str:
        short = str(row_id)[:8]
        stem = file_stem(text, fallback=short)
        if stem.casefold() in self._taken:
            stem = f"{stem} ({short})"
        self._taken.add(stem.casefold())
        return stem


def utc_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def local(value: datetime) -> datetime:
    """The laptop's local time, for the date and time columns people read."""
    return value.astimezone()


def number(value: float) -> str:
    """7.5 → "7.5", 8.0 → "8", never scientific notation."""
    if not math.isfinite(value):
        return str(value)
    if value.is_integer():
        return str(int(value))
    return f"{round(value, 6):f}".rstrip("0").rstrip(".")


def metric_value(metric: Metric, event: Event) -> tuple[str, str]:
    """(value, unit) of a log, in the units people think in. Durations are stored in
    seconds (D-040) and exported in minutes."""
    num = event.value_num
    match metric.type:
        case "boolean":
            return ("yes" if num == 1 else "no"), ""
        case "duration":
            return ("" if num is None else number(num / 60)), "min"
        case "number":
            return ("" if num is None else number(num)), metric.unit or ""
        case "scale":
            return ("" if num is None else number(num)), "of 5"
        case _:  # choice, text
            return event.value_text or "", ""


def cell(value: Any) -> str:
    """A CSV cell. Text that a spreadsheet would run as a formula gets a leading
    apostrophe; numbers (including negative ones) are left alone."""
    if value is None:
        return ""
    text = str(value)
    if text.startswith(_FORMULA_START):
        try:
            float(text)
        except ValueError:
            return "'" + text
    return text


def csv_text(header: Sequence[str], rows: Iterable[Sequence[Any]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(header)
    for row in rows:
        writer.writerow([cell(value) for value in row])
    return buffer.getvalue()


def _yaml_value(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def front_matter(fields: dict[str, Any]) -> str:
    """YAML front matter. Keys with a None value are left out."""
    lines = [f"{key}: {_yaml_value(value)}" for key, value in fields.items() if value is not None]
    return "---\n" + "\n".join(lines) + "\n---\n"


# --- Files ------------------------------------------------------------------------------


def metric_csv(metric: Metric, logs: Sequence[Event]) -> str:
    rows = []
    for event in logs:
        when = local(event.ts)
        value, unit = metric_value(metric, event)
        rows.append(
            [
                when.date().isoformat(),
                when.strftime("%H:%M"),
                value,
                unit,
                utc_iso(event.ts),
                event.id,
            ]
        )
    return csv_text(["date", "time", "value", "unit", "timestamp_utc", "id"], rows)


def quick_logs_csv(logs: Sequence[Event], tracker_names: dict[str, str]) -> str:
    rows = []
    for event in logs:
        when = local(event.ts)
        tracker_id = event.payload.get("tracker_id")
        tracker = tracker_names.get(str(tracker_id), "") if tracker_id else ""
        rows.append(
            [
                when.date().isoformat(),
                when.strftime("%H:%M"),
                event.value_text or "",
                tracker,
                utc_iso(event.ts),
                event.id,
            ]
        )
    return csv_text(["date", "time", "text", "tracker", "timestamp_utc", "id"], rows)


def tasks_csv(tasks: Sequence[Task], area_names: dict[Any, str]) -> str:
    rows = [
        [
            task.title,
            task.status,
            area_names.get(task.area_id, "") if task.area_id else "",
            task.due_date.isoformat() if task.due_date else "",
            task.starts_on.isoformat() if task.starts_on else "",
            task.rrule or "",
            task.est_minutes if task.est_minutes is not None else "",
            task.notes or "",
            utc_iso(task.created_at),
            task.id,
        ]
        for task in tasks
    ]
    header = [
        "title", "status", "area", "due_date", "starts_on", "repeats",
        "est_minutes", "notes", "created_utc", "id",
    ]  # fmt: skip
    return csv_text(header, rows)


def task_completions_csv(done: Sequence[Event], tasks: dict[Any, Task]) -> str:
    rows = []
    for event in done:
        task = tasks.get(event.task_id)
        when = local(event.ts)
        rows.append(
            [
                task.title if task else "",
                event.payload.get("occurrence_date") or "",
                when.date().isoformat(),
                when.strftime("%H:%M"),
                utc_iso(event.ts),
                event.task_id,
                event.id,
            ]
        )
    header = ["task", "occurrence_date", "date", "time", "timestamp_utc", "task_id", "id"]
    return csv_text(header, rows)


def node_markdown(node: Node, area: str | None, links: Sequence[str]) -> str:
    fields: dict[str, Any] = {
        "id": str(node.id),
        "type": node.type,
        "title": node.title,
        "status": node.status,
        "area": area,
        "source_url": node.source_url,
        "private": node.private,
        "created": utc_iso(node.created_at),
        "updated": utc_iso(node.updated_at),
        "metadata": node.metadata_ or None,
        "links": [f"[[{stem}]]" for stem in links] or None,
    }
    body = (node.body or "").strip()
    return front_matter(fields) + ("\n" + body + "\n" if body else "")


def task_markdown(task: Task, area: str | None, done_on: Sequence[str]) -> str:
    fields: dict[str, Any] = {
        "id": str(task.id),
        "status": task.status,
        "area": area,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "starts_on": task.starts_on.isoformat() if task.starts_on else None,
        "repeats": task.rrule,
        "est_minutes": task.est_minutes,
        "done_on": list(done_on) or None,
        "created": utc_iso(task.created_at),
        "updated": utc_iso(task.updated_at),
    }
    notes = (task.notes or "").strip()
    return front_matter(fields) + f"\n# {task.title}\n" + ("\n" + notes + "\n" if notes else "")


def tracker_structure(
    areas: Sequence[Area],
    trackers: Sequence[Tracker],
    metrics: Sequence[Metric],
    metric_files: dict[Any, str],
    exported_at: datetime,
) -> str:
    """Areas → trackers → metrics as JSON, archived ones included (history is permanent)."""

    def metric_json(m: Metric) -> dict[str, Any]:
        return {
            "id": str(m.id),
            "name": m.name,
            "type": m.type,
            "unit": m.unit,
            "options": m.options,
            "target": m.target,
            "version": m.version,
            "supersedes": str(m.supersedes) if m.supersedes else None,
            "sort_order": m.sort_order,
            "archived_at": utc_iso(m.archived_at),
            "csv": metric_files.get(m.id),
        }

    def tracker_json(t: Tracker) -> dict[str, Any]:
        return {
            "id": str(t.id),
            "name": t.name,
            "description": t.description,
            "cadence": t.cadence,
            "cadence_days": t.cadence_days,
            "sort_order": t.sort_order,
            "archived_at": utc_iso(t.archived_at),
            "metrics": [metric_json(m) for m in metrics if m.tracker_id == t.id],
        }

    structure = {
        "exported_at": utc_iso(exported_at),
        "areas": [
            {
                "id": str(a.id),
                "name": a.name,
                "colour": a.colour,
                "icon": a.icon,
                "gamified": a.gamified,
                "sort_order": a.sort_order,
                "archived_at": utc_iso(a.archived_at),
                "trackers": [tracker_json(t) for t in trackers if t.area_id == a.id],
            }
            for a in areas
        ],
    }
    return json.dumps(structure, ensure_ascii=False, indent=2) + "\n"
