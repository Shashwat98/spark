"""A week of Today's companion notes on the real model (P2-23, D-089), on a THROWAWAY database.

    $env:DATABASE_URL = "...spark_e2e"
    uv run python -u scripts/companion_eval.py

Seeds a realistic week (Sleep, Guitar, Mood, a Tue/Sat run, a few tasks, a kept idea and
a journal entry), with a quiet Thursday and a Saturday with nothing logged, then writes
each day's note with the real `companion_note` job, as Today would ask for it. Writes
docs/evals/companion-notes.md: each day's facts, the note (or why it fell back to a canned
line), and how long it took. Refuses to run unless the database name ends in `_e2e`.
"""

import asyncio
import json
import sys
import time
import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import delete, make_url, text

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.models import Area, Event, Job, Metric, Node, Setting, Task, Tracker
from app.services import companion
from app.services import jobs as queue
from app.services.ollama import ollama_reachable
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker

REPORT = Path(__file__).resolve().parents[2] / "docs" / "evals" / "companion-notes.md"
MONDAY = date(2026, 10, 19)


def row(**fields: Any) -> dict[str, Any]:
    now = datetime.now(UTC)
    return {
        "id": uuid.uuid4(),
        "created_at": now,
        "updated_at": now,
        "origin_device": "eval",
    } | fields


def at(day: date, hour: int) -> datetime:
    return datetime(day.year, day.month, day.day, hour, tzinfo=UTC).astimezone(UTC)


async def seed() -> None:
    async with get_sessionmaker()() as s, s.begin():
        await s.execute(
            text("TRUNCATE areas, trackers, metrics, events, tasks, nodes, edges, jobs CASCADE")
        )
        health, music = Area(**row(name="Health")), Area(**row(name="Music"))
        s.add_all([health, music])
        await s.flush()
        sleep = Tracker(**row(area_id=health.id, name="Sleep", cadence="daily"))
        mood = Tracker(**row(area_id=health.id, name="Mood", cadence="daily"))
        run = Tracker(**row(area_id=health.id, name="Run", cadence="days", cadence_days=[2, 6]))
        guitar = Tracker(**row(area_id=music.id, name="Guitar", cadence="daily"))
        s.add_all([sleep, mood, run, guitar])
        await s.flush()
        m = {
            "sleep": Metric(**row(tracker_id=sleep.id, name="Sleep", type="number", unit="h")),
            "mood": Metric(**row(tracker_id=mood.id, name="Mood", type="scale")),
            "run": Metric(**row(tracker_id=run.id, name="Run", type="boolean")),
            "guitar": Metric(**row(tracker_id=guitar.id, name="Guitar", type="duration")),
        }
        s.add_all(m.values())
        await s.flush()
        week = {  # day offset → logs; Thursday is quiet, Saturday has nothing
            0: {"sleep": 7, "mood": 3, "guitar": 1200},
            1: {"sleep": 6.5, "mood": 4, "run": 1, "guitar": 1800},
            2: {"sleep": 8, "mood": 4},
            3: {"sleep": 7.5},
            4: {"sleep": 7, "mood": 5, "guitar": 2700},
            5: {},
            6: {"sleep": 9, "mood": 4, "guitar": 600},
        }
        for offset, logs in week.items():
            day = MONDAY + timedelta(days=offset)
            for key, value in logs.items():
                s.add(
                    Event(
                        **row(
                            kind="metric_log",
                            metric_id=m[key].id,
                            ts=at(day, 8),
                            value_num=value,
                            payload={},
                        )
                    )
                )
        for offset, title in [
            (1, "Send the cover letter"),
            (4, "Book the dentist"),
            (6, "Water the plants"),
        ]:
            task = Task(**row(title=title, status="open"))
            s.add(task)
            await s.flush()
            s.add(
                Event(
                    **row(
                        kind="task_done",
                        task_id=task.id,
                        ts=at(MONDAY + timedelta(days=offset), 10),
                        payload={},
                    )
                )
            )
        s.add(
            Node(
                **row(
                    type="idea",
                    title="Magnetic sail",
                    metadata_={},
                    created_at=at(MONDAY + timedelta(days=2), 9),
                )
            )
        )
        s.add(
            Node(
                **row(
                    type="journal_entry",
                    title="Night",
                    body="…",
                    private=True,
                    metadata_={},
                    created_at=at(MONDAY + timedelta(days=4), 22),
                )
            )
        )


async def note_for(day: date) -> tuple[dict[str, Any], dict[str, Any], float]:
    async with get_sessionmaker()() as s, s.begin():
        await s.execute(delete(Setting).where(Setting.key == companion.KEY))
        found = await companion.facts(s, day, tz=UTC)
        job_id = await queue.enqueue(s, queue.JobSpec("companion_note", {"day": day.isoformat()}))
    root = get_settings().ollama_root
    worker = Worker(
        get_sessionmaker(),
        lambda: ollama_reachable(root),
        {"companion_note": HANDLERS["companion_note"]},
    )
    started = time.monotonic()
    while await worker.run_once():
        pass
    await worker.close()
    async with get_sessionmaker()() as s:
        job = await s.get(Job, job_id)
        assert job is not None
        outcome = {"status": job.status, "text": (job.output or {}).get("text"), "error": job.error}
    return found, outcome, time.monotonic() - started


async def main() -> int:
    database = make_url(get_settings().database_url).database or ""
    if not database.endswith("_e2e"):
        print(f"Refusing: {database} isn't a throwaway database (needs a name ending in _e2e).")
        return 2
    await seed()
    lines = [
        "# Today's companion notes: a week on the real model (P2-23)",
        "",
        f"Model `{get_settings().llm_model}`, prompt `companion_note` v1, "
        f"generated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `scripts/companion_eval.py` "
        "on a throwaway database. The week: Sleep every day but Saturday, Mood most days, "
        "Guitar four times, a run on Tuesday; Thursday is quiet and Saturday has nothing "
        "logged. A note that breaks the rules twice falls back to a canned line on the device.",
        "",
    ]
    for offset in range(7):
        day = MONDAY + timedelta(days=offset)
        found, outcome, seconds = await note_for(day)
        shown = (
            outcome["text"]
            or f"(canned line; {outcome['status']}: {(outcome['error'] or '')[:160]})"
        )
        print(f"{day:%a %d %b}: {shown}  [{seconds:.0f} s]")
        lines += [
            f"## {day:%A %d %B}",
            "",
            f"> {shown}",
            "",
            f"{seconds:.0f} s · facts: `{json.dumps(found, ensure_ascii=False)}`",
            "",
        ]
    REPORT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    await get_engine().dispose()
    print(f"Wrote {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
