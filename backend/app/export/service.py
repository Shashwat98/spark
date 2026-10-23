"""Run an export (P1-18, D-031): Markdown, CSV and JSON plus a pg_dump, into EXPORT_DIR.

    EXPORT_DIR/
      brain/<title>.md               one per note, idea and link
      tasks/<title>.md               one per task
      metrics/<area> - <tracker> - <metric>.csv
      tasks.csv  task-completions.csv  quick-logs.csv
      trackers.json                  areas → trackers → metrics
      export.json                    what the last export wrote (read by Settings)
      db/spark-YYYY-MM-DD-HHMM.dump  the newest 30 are kept
      attachments/<sha256>.pdf       a copy of every file in DATA_DIR/attachments (P2-09)

The readable files are rebuilt in a staging folder and then swapped in, so a deleted note
disappears from the export and an export that fails part-way leaves the last good files.
Only the names above are replaced; anything else in EXPORT_DIR (a `.git` folder for
history, say) is left alone. Deleted (tombstoned) rows aren't exported; archived ones are.

Attachments are mirrored, not rebuilt: files are named by their content, so only new ones
are copied, and none is ever removed (D-075).
"""

import asyncio
import logging
import shutil
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.export import render
from app.export.dump import DumpError, DumpTarget, dump_name, pg_dump, prune
from app.models import Area, Edge, Event, Metric, Node, Task, Tracker
from app.schemas.export import ExportCounts, ExportOut, ExportTrigger
from app.services.errors import Conflict

log = logging.getLogger(__name__)

MANIFEST = "export.json"
STAGING = ".export-staging"
DB_FOLDER = "db"
ATTACHMENTS_FOLDER = "attachments"
# Everything the export owns at the top of EXPORT_DIR, apart from db/ (dumps accumulate).
OWNED = (
    "brain", "tasks", "metrics", "tasks.csv", "task-completions.csv", "quick-logs.csv",
    "trackers.json",
)  # fmt: skip

_lock = asyncio.Lock()  # one export at a time (a manual one during the nightly waits)


@dataclass
class Snapshot:
    areas: list[Area]
    trackers: list[Tracker]
    metrics: list[Metric]
    metric_logs: list[Event]
    quick_logs: list[Event]
    tasks: list[Task]
    task_done: list[Event]
    nodes: list[Node]
    edges: list[Edge]


class ExportFailed(Conflict):
    pass


async def read_snapshot(session: AsyncSession) -> Snapshot:
    """Every live row the export needs, read in one snapshot."""
    if not session.in_transaction():
        await session.connection(execution_options={"isolation_level": "REPEATABLE READ"})

    async def live(model: Any, *where: Any, order: tuple[Any, ...] = ()) -> list[Any]:
        query = select(model).where(model.deleted_at.is_(None), *where)
        query = query.order_by(*order, model.created_at, model.id)
        return list((await session.scalars(query)).all())

    areas: list[Area] = await live(Area, order=(Area.sort_order.nulls_last(),))
    area_ids = [a.id for a in areas]
    trackers: list[Tracker] = await live(
        Tracker, Tracker.area_id.in_(area_ids), order=(Tracker.sort_order.nulls_last(),)
    )
    metrics: list[Metric] = await live(
        Metric,
        Metric.tracker_id.in_([t.id for t in trackers]),
        order=(Metric.sort_order.nulls_last(),),
    )
    metric_logs: list[Event] = await live(
        Event,
        Event.kind == "metric_log",
        Event.metric_id.in_([m.id for m in metrics]),
        # TODO(phase-2): proposed logs from quick-log mapping aren't confirmed values yet.
        Event.payload["status"].astext.is_distinct_from("proposed"),
        order=(Event.ts,),
    )
    quick_logs: list[Event] = await live(Event, Event.kind == "quick_log", order=(Event.ts,))
    tasks: list[Task] = await live(Task)
    task_done: list[Event] = await live(
        Event,
        Event.kind == "task_done",
        Event.task_id.in_([t.id for t in tasks]),
        order=(Event.ts,),
    )
    nodes: list[Node] = await live(Node)
    node_ids = [n.id for n in nodes]
    edges: list[Edge] = await live(
        Edge,
        Edge.status.in_(("manual", "kept")),
        Edge.src.in_(node_ids),
        Edge.dst.in_(node_ids),
    )
    return Snapshot(
        areas, trackers, metrics, metric_logs, quick_logs, tasks, task_done, nodes, edges
    )


def _write(path: Path, text: str, *, bom: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8-sig" if bom else "utf-8"))


def stage_files(snap: Snapshot, staging: Path, exported_at: datetime) -> ExportCounts:
    """Write every readable file into `staging` (blocking; run in a thread)."""
    area_names = {a.id: a.name for a in snap.areas}
    trackers = {t.id: t for t in snap.trackers}

    # Metrics: one CSV each, every version its own file.
    logs_by_metric: dict[Any, list[Event]] = defaultdict(list)
    for event in snap.metric_logs:
        logs_by_metric[event.metric_id].append(event)
    metric_files: dict[Any, str] = {}
    (staging / "metrics").mkdir(parents=True, exist_ok=True)
    stems = render.StemAllocator()
    for metric in snap.metrics:
        tracker = trackers[metric.tracker_id]
        label = f"{area_names[tracker.area_id]} - {tracker.name} - {metric.name}"
        if metric.version > 1:
            label += f" (v{metric.version})"
        stem = stems.take(label, metric.id)
        metric_files[metric.id] = f"metrics/{stem}.csv"
        csv = render.metric_csv(metric, logs_by_metric[metric.id])
        _write(staging / "metrics" / f"{stem}.csv", csv, bom=True)

    _write(
        staging / "trackers.json",
        render.tracker_structure(
            snap.areas, snap.trackers, snap.metrics, metric_files, exported_at
        ),
    )
    tracker_names = {str(t.id): t.name for t in snap.trackers}
    _write(
        staging / "quick-logs.csv", render.quick_logs_csv(snap.quick_logs, tracker_names), bom=True
    )

    # Tasks: a CSV of all of them, a CSV of completions, and a Markdown file each.
    tasks_by_id = {t.id: t for t in snap.tasks}
    _write(staging / "tasks.csv", render.tasks_csv(snap.tasks, area_names), bom=True)
    _write(
        staging / "task-completions.csv",
        render.task_completions_csv(snap.task_done, tasks_by_id),
        bom=True,
    )
    done_on: dict[Any, list[str]] = defaultdict(list)
    for event in snap.task_done:
        occurrence = event.payload.get("occurrence_date")
        done_on[event.task_id].append(
            str(occurrence) if occurrence else render.local(event.ts).date().isoformat()
        )
    (staging / "tasks").mkdir(parents=True, exist_ok=True)
    stems = render.StemAllocator()
    for task in snap.tasks:
        stem = stems.take(task.title, task.id)
        area = area_names.get(task.area_id) if task.area_id else None
        _write(
            staging / "tasks" / f"{stem}.md",
            render.task_markdown(task, area, sorted(done_on[task.id])),
        )

    # Brain: one Markdown file per node; links name the other file, as [[wikilinks]].
    (staging / "brain").mkdir(parents=True, exist_ok=True)
    stems = render.StemAllocator()
    node_stems = {node.id: stems.take(node.title, node.id) for node in snap.nodes}
    links: dict[Any, list[str]] = defaultdict(list)
    for edge in snap.edges:
        links[edge.src].append(node_stems[edge.dst])
    for node in snap.nodes:
        area = area_names.get(node.area_id) if node.area_id else None
        _write(
            staging / "brain" / f"{node_stems[node.id]}.md",
            render.node_markdown(node, area, links[node.id]),
        )

    return ExportCounts(
        areas=len(snap.areas),
        trackers=len(snap.trackers),
        metrics=len(snap.metrics),
        metric_logs=len(snap.metric_logs),
        quick_logs=len(snap.quick_logs),
        tasks=len(snap.tasks),
        task_completions=len(snap.task_done),
        nodes=len(snap.nodes),
    )


def _remove(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def write_export(snap: Snapshot, root: Path, exported_at: datetime) -> ExportCounts:
    """Stage the readable files, then swap them into `root` (blocking; run in a thread)."""
    staging = root / STAGING
    try:
        root.mkdir(parents=True, exist_ok=True)
        _remove(staging)
        staging.mkdir()
        counts = stage_files(snap, staging, exported_at)
        for name in OWNED:
            _remove(root / name)
            (staging / name).replace(root / name)
        staging.rmdir()
    except OSError as exc:
        where = exc.filename or root
        raise ExportFailed(
            f"Couldn’t write to {where} ({exc.strerror or exc}). If a file there is open "
            "in another program, close it and export again."
        ) from exc
    return counts


def mirror_attachments(data_dir: Path | None, root: Path) -> int:
    """Copy attachment files that aren't in EXPORT_DIR/attachments yet (blocking). Returns
    how many files the mirror holds."""
    source = data_dir / ATTACHMENTS_FOLDER if data_dir is not None else None
    if source is None or not source.is_dir():
        return 0
    dest = root / ATTACHMENTS_FOLDER
    count = 0
    try:
        dest.mkdir(parents=True, exist_ok=True)
        for file in sorted(source.iterdir()):
            if not file.is_file():
                continue  # .incoming: uploads still arriving
            target = dest / file.name
            if not target.is_file() or target.stat().st_size != file.stat().st_size:
                partial = dest / (file.name + ".partial")
                shutil.copyfile(file, partial)
                partial.replace(target)
            count += 1
    except OSError as exc:
        raise ExportFailed(f"Couldn’t copy attachments to {dest} ({exc.strerror or exc}).") from exc
    return count


def write_manifest(root: Path, result: ExportOut) -> None:
    partial = root / (MANIFEST + ".partial")
    partial.write_text(result.model_dump_json(indent=2) + "\n", encoding="utf-8")
    partial.replace(root / MANIFEST)


def read_last(root: Path | None) -> ExportOut | None:
    """The last finished export, from its manifest; None if there isn't a readable one."""
    if root is None:
        return None
    try:
        return ExportOut.model_validate_json((root / MANIFEST).read_bytes())
    except (OSError, ValueError):
        return None


async def run_export(
    session: AsyncSession,
    export_dir: Path | None,
    *,
    trigger: ExportTrigger,
    dump: DumpTarget,
    files: Path | None = None,
) -> ExportOut:
    """Export everything to `export_dir`. The readable files must succeed (else
    ExportFailed); the database backup is reported, not raised, if it fails."""
    if export_dir is None:
        raise ExportFailed("Export isn’t set up yet: add EXPORT_DIR to the laptop’s .env.")
    async with _lock:
        exported_at = datetime.now(UTC)
        snapshot = await read_snapshot(session)
        counts = await asyncio.to_thread(write_export, snapshot, export_dir, exported_at)
        counts.attachments = await asyncio.to_thread(mirror_attachments, files, export_dir)

        dump_file: str | None = None
        dump_bytes: int | None = None
        dump_error: str | None = None
        dest = export_dir / DB_FOLDER / dump_name(render.local(exported_at))
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dump_bytes = await asyncio.to_thread(pg_dump, dest, dump)
            dump_file = f"{DB_FOLDER}/{dest.name}"
            await asyncio.to_thread(prune, dest.parent)
        except (DumpError, OSError) as exc:
            dump_error = str(exc)
            log.warning("Export %s: the database backup failed: %s", trigger, exc)

        result = ExportOut(
            exported_at=exported_at,
            trigger=trigger,
            folder=str(export_dir),
            counts=counts,
            dump_file=dump_file,
            dump_bytes=dump_bytes,
            dump_error=dump_error,
        )
        await asyncio.to_thread(write_manifest, export_dir, result)
        return result
