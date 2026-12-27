"""Offline sync: push (row-level last-write-wins) and pull (by server_seq). ARCHITECTURE §4.

Push applies each change in its own savepoint, so one bad change is rejected with a
reason and the rest still apply. Rows are validated with the same rules as the REST API,
except that a parent only has to exist (not be live): a phone may add a tracker to an
area the laptop deleted meanwhile, and that data must not be lost. Tombstones get only
structural checks, so an Undo never fails.
"""

import logging
import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy import inspect, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Area,
    Attachment,
    CalendarEvent,
    Edge,
    Event,
    Metric,
    Node,
    SyncableMixin,
    SyncConflict,
    Task,
    Tracker,
)
from app.schemas.attachments import AttachmentOut
from app.schemas.calendar import CalendarEventOut
from app.schemas.edges import EdgeOut
from app.schemas.events import EventOut
from app.schemas.goals import PLAN_METADATA
from app.schemas.nodes import NodeOut
from app.schemas.sync import (
    SERVER_OWNED_FIELDS,
    AreaRow,
    AttachmentRow,
    Change,
    EdgeRow,
    EventRow,
    MetricRow,
    NodeRow,
    PulledRow,
    PushResult,
    Rejected,
    TaskRow,
    TrackerRow,
)
from app.schemas.tasks import TaskOut
from app.schemas.tracking import AreaOut, MetricOut, TrackerOut
from app.services import distill, research_forms, wikilinks
from app.services.common import now
from app.services.edges import check_edge
from app.services.errors import Invalid
from app.services.events import check_event
from app.services.jobs import Arrival, enqueue_for
from app.services.jobs import enqueue as queue_job
from app.services.nodes import (
    capture_metadata,
    check_capture_fields,
    check_file_title,
    check_source_change,
    check_status,
    check_type_change,
    default_private,
    derive_title,
)
from app.services.radar import is_radar_paper
from app.services.tasks import check_exceptions, check_schedule, check_start_time
from app.services.tracking_rules import check_cadence, check_metric_config

log = logging.getLogger(__name__)

MAX_CLOCK_SKEW = timedelta(hours=24)
_TIME_FIELDS = ("created_at", "updated_at", "deleted_at")

Columns = dict[str, Any]
Validator = Callable[[AsyncSession, Any, Any], Awaitable[Columns]]


@dataclass(frozen=True)
class TableSpec:
    model: type[SyncableMixin]
    row: type[BaseModel]
    out: Callable[[Any], dict[str, Any]]
    validate: Validator
    # False for tables only the laptop writes: devices pull them and can't push them.
    device_writes: bool = True


def _columns(model: type[SyncableMixin], row: BaseModel) -> Columns:
    """The row's values for the model's columns, as sent (structural only)."""
    names = {attr.key for attr in model.__mapper__.column_attrs}  # type: ignore[attr-defined]
    return {k: v for k, v in row.model_dump().items() if k in names and k != "server_seq"}


# ---------------------------------------------------------------- per-table rules


async def _area(_session: AsyncSession, row: AreaRow, _existing: Area | None) -> Columns:
    return _columns(Area, row)


async def _tracker(_session: AsyncSession, row: TrackerRow, _existing: Tracker | None) -> Columns:
    return _columns(Tracker, row) | {"cadence_days": check_cadence(row.cadence, row.cadence_days)}


async def _metric(_session: AsyncSession, row: MetricRow, existing: Metric | None) -> Columns:
    if existing is not None and existing.type != row.type:
        raise Invalid("A metric's type can't change; a type change is a new version (supersedes).")
    unit, options, target = check_metric_config(row.type, row.unit, row.options, row.target)
    return _columns(Metric, row) | {"unit": unit, "options": options, "target": target}


async def _task(_session: AsyncSession, row: TaskRow, _existing: Task | None) -> Columns:
    due_date, starts_on, rule = check_schedule(row.due_date, row.starts_on, row.rrule)
    start_time = check_start_time(row.start_time, due_date, rule)
    return _columns(Task, row) | {
        "due_date": due_date,
        "starts_on": starts_on,
        "rrule": rule,
        "start_time": start_time,
        "exceptions": check_exceptions(row.exceptions, rule),
    }


async def _event(session: AsyncSession, row: EventRow, _existing: Event | None) -> Columns:
    return await check_event(session, row) | {"deleted_at": row.deleted_at}


async def _node(_session: AsyncSession, row: NodeRow, existing: Node | None) -> Columns:
    if existing is not None:
        check_type_change(existing.type, row.type)
    check_status(
        row.status,
        existing.status if existing else None,
        resuggestable=existing is not None
        and (is_radar_paper(existing) or distill.is_proposal(existing)),
    )
    source_url = check_capture_fields(row.type, row.source_url)
    body = row.body.strip() if row.body else None
    check_file_title(row.type, source_url, row.title, body)
    if existing is not None and existing.type == "source" == row.type:
        check_source_change(existing.source_url, source_url)
    if existing is None:
        content_changed, url_changed = True, False
    else:
        url_changed = existing.source_url != source_url
        content_changed = (
            url_changed or existing.body != (body or None) or existing.type != row.type
        )
    columns = _columns(Node, row) | {
        "title": row.title or derive_title(body, source_url),
        "body": body or None,
        "source_url": source_url,
        "private": default_private(row.type, row.private),
        "metadata_": capture_metadata(
            row.type,
            source_url,
            existing.metadata_ if existing else {},
            content_changed=content_changed,
            url_changed=url_changed,
            save_pdf=row.metadata.save_pdf,
        ),
    }
    if row.type in PLAN_METADATA:
        columns["metadata_"] = _plan_metadata(row.type, columns["metadata_"], row.metadata)
    return _with_form_edit(columns, row)


def _plan_metadata(node_type: str, current: dict[str, Any], sent: BaseModel) -> dict[str, Any]:
    """A goal, milestone or target's metadata as a device wrote it, checked (D-098a). The
    laptop's own keys (`processed`, `unresolved_links`, later the conversation) stay."""
    try:
        plan = PLAN_METADATA[node_type].model_validate(sent.model_dump())
    except ValidationError as exc:
        raise Invalid(f"metadata: {_first_error(exc)}") from exc
    return current | plan.model_dump(mode="json")


def _with_form_edit(columns: Columns, row: NodeRow) -> Columns:
    """A research form the person edited on a device becomes theirs (P2-12)."""
    metadata = research_forms.accept_edit(
        columns["metadata_"], row.metadata.research_form, row.updated_at
    )
    metadata = research_forms.accept_request(metadata, row.metadata.research_form_requested)
    return columns | {"metadata_": metadata}


async def _edge(_session: AsyncSession, row: EdgeRow, existing: Edge | None) -> Columns:
    check_edge(row.id, row.src, row.dst, row.type, row.status, existing)
    # reason, score and expires_at are the laptop's (SERVER_OWNED_FIELDS), so they're
    # not in the row and stay as stored.
    return _columns(Edge, row)


async def _attachment(
    _session: AsyncSession, row: AttachmentRow, existing: Attachment | None
) -> Columns:
    if existing is not None and (existing.node_id, existing.sha256, existing.size_bytes) != (
        row.node_id,
        row.sha256,
        row.size_bytes,
    ):
        raise Invalid("An attachment's file can't change; attach the new file instead.")
    return _columns(Attachment, row)


async def _laptop_only(_session: AsyncSession, _row: Any, _existing: Any) -> Columns:
    raise Invalid("Only the laptop writes these.")  # never reached: _apply refuses first


def _node_out(node: Any) -> dict[str, Any]:
    return NodeOut.from_node(node).model_dump(mode="json")


def _out(schema: type[BaseModel]) -> Callable[[Any], dict[str, Any]]:
    return lambda obj: schema.model_validate(obj).model_dump(mode="json")


# Push applies changes in this order (stable within a table), so parents come first.
TABLES: dict[str, TableSpec] = {
    "areas": TableSpec(Area, AreaRow, _out(AreaOut), _area),
    "trackers": TableSpec(Tracker, TrackerRow, _out(TrackerOut), _tracker),
    "metrics": TableSpec(Metric, MetricRow, _out(MetricOut), _metric),
    "nodes": TableSpec(Node, NodeRow, _node_out, _node),
    "edges": TableSpec(Edge, EdgeRow, _out(EdgeOut), _edge),
    "attachments": TableSpec(Attachment, AttachmentRow, _out(AttachmentOut), _attachment),
    "tasks": TableSpec(Task, TaskRow, _out(TaskOut), _task),
    "events": TableSpec(Event, EventRow, _out(EventOut), _event),
    # Read from Google by the laptop (P3-11); devices only pull them (D-097).
    "calendar_events": TableSpec(
        CalendarEvent, CalendarEventOut, _out(CalendarEventOut), _laptop_only, device_writes=False
    ),
}
# TODO(phase-4): companion_facts join sync with their API.
_RANK = {name: i for i, name in enumerate(TABLES)}


def _tombstone_columns(spec: TableSpec, row: Any, existing: Any) -> Columns:
    """Structural-only columns for a tombstone, so deletes (and Undo) always apply."""
    columns = _columns(spec.model, row)
    if spec.model is Node:
        try:
            title = row.title or derive_title(row.body, row.source_url)
        except Invalid:
            title = "Untitled"
        columns |= {
            "title": title,
            "metadata_": existing.metadata_ if existing else {"processed": False},
        }
    if spec.model is Event and columns.get("ts") is None:
        columns["ts"] = row.created_at
    return columns


# ---------------------------------------------------------------- push


def _clamp_future_times(table: str, row: BaseModel, received: datetime) -> BaseModel:
    """Clamp timestamps more than 24 h ahead of the server to the server's time."""
    limit = received + MAX_CLOCK_SKEW
    updates = {}
    for field in _TIME_FIELDS:
        value = getattr(row, field, None)
        if value is not None and value > limit:
            log.warning(
                "Clamped %s.%s of %s from %s to %s (clock skew)",
                table,
                field,
                getattr(row, "id", "?"),
                value.isoformat(),
                received.isoformat(),
            )
            updates[field] = received
    return row.model_copy(update=updates) if updates else row


def _first_error(exc: ValidationError) -> str:
    err = exc.errors()[0]
    where = ".".join(str(p) for p in err["loc"])
    return f"{where}: {err['msg']}" if where else str(err["msg"])


def _differs(existing: Any, columns: Columns) -> bool:
    return any(getattr(existing, k) != v for k, v in columns.items() if k != "id")


async def _apply(
    session: AsyncSession, change: Change, received: datetime
) -> tuple[uuid.UUID, Arrival | None]:
    """Apply one change. Returns the row's id and, if it wrote something, what arrived."""
    spec = TABLES.get(change.table)
    if spec is None:
        raise Invalid(f"Table {change.table} isn't synced.")
    if not spec.device_writes:
        raise Invalid(f"Only the laptop writes {change.table}; devices pull them.")
    data = {k: v for k, v in change.row.items() if k not in SERVER_OWNED_FIELDS}
    try:
        row: Any = spec.row.model_validate(data)
    except ValidationError as exc:
        raise Invalid(_first_error(exc)) from exc
    row = _clamp_future_times(change.table, row, received)

    existing: Any = await session.get(spec.model, row.id)
    if row.deleted_at is not None:
        columns = _tombstone_columns(spec, row, existing)
    else:
        columns = await spec.validate(session, row, existing)

    arrival = None
    if existing is None:
        created = spec.model(**columns)
        session.add(created)
        arrival = Arrival(change.table, created, created=True)
    elif row.updated_at > existing.updated_at:
        changed = frozenset(
            k for k, v in columns.items() if k != "id" and getattr(existing, k) != v
        )
        for key, value in columns.items():
            if key != "id":
                setattr(existing, key, value)
        arrival = Arrival(change.table, existing, created=False, changed=changed)
    elif _differs(existing, columns):
        # Last-write-wins: the stored row is newer (or the same age), so it stays.
        session.add(
            SyncConflict(
                table_name=change.table,
                row_id=row.id,
                kept=spec.out(existing),
                discarded=row.model_dump(mode="json"),
                resolved_by="lww",
            )
        )
    # else: the same version again, e.g. a re-sent batch. Nothing to do.
    await session.flush()
    return uuid.UUID(str(row.id)), arrival


async def push(session: AsyncSession, changes: Sequence[Change]) -> PushResult:
    """Apply a batch from a client's outbox and queue the work it needs. The caller commits."""
    received = now()
    order = sorted(range(len(changes)), key=lambda i: (_RANK.get(changes[i].table, len(_RANK)), i))
    accepted: list[uuid.UUID] = []
    arrivals: list[Arrival] = []
    rejected: list[Rejected] = []
    # A change that refers to a row later in the same batch (e.g. a metric's new version
    # queued before the metric it supersedes) gets one more try after the rest.
    deferred: list[Change] = []
    for i in order:
        change = changes[i]
        try:
            async with session.begin_nested():
                row_id, arrival = await _apply(session, change, received)
            accepted.append(row_id)
            if arrival is not None:
                arrivals.append(arrival)
        except Invalid as exc:
            rejected.append(_rejected(change, exc.detail))
        except DBAPIError as exc:
            if _is_missing_reference(exc):
                deferred.append(change)
            else:
                rejected.append(_rejected(change, _database_reason(exc)))
    for change in deferred:
        try:
            async with session.begin_nested():
                row_id, arrival = await _apply(session, change, received)
            accepted.append(row_id)
            if arrival is not None:
                arrivals.append(arrival)
        except Invalid as exc:
            rejected.append(_rejected(change, exc.detail))
        except DBAPIError as exc:
            rejected.append(_rejected(change, _database_reason(exc)))
    # Wikilinks: nodes that arrived get their mentions (after the batch's own edges, so a
    # device's identical mentions are already there), and an edited research form its chunk
    # and radar queries; then the laptop's work on what arrived (ingest, quick-log mapping,
    # distill), in the same transaction.
    for arrival in arrivals:
        if arrival.table == "nodes":
            await _fresh(session, arrival.row)
            await _relink_safely(session, arrival)
            if arrival.created or "metadata_" in arrival.changed:
                await _fresh(session, arrival.row)
                await _apply_form_safely(session, arrival)
    for arrival in arrivals:
        await _fresh(session, arrival.row)
    await enqueue_for(session, arrivals)
    return PushResult(accepted=accepted, rejected=rejected)


async def _fresh(session: AsyncSession, row: SyncableMixin) -> None:
    """Reload a row a rolled-back savepoint expired (a later change to it was refused, or the
    work on it failed): reading an expired attribute would load it outside the async context."""
    state = inspect(row, raiseerr=False)
    if state is not None and state.expired_attributes:
        await session.refresh(row)


async def _relink_safely(session: AsyncSession, arrival: Arrival) -> None:
    """Update mentions for a node that arrived; a failure here never loses the push."""
    node = arrival.row
    node_id = node.id  # the log line mustn't touch the row a failure expired
    try:
        async with session.begin_nested():
            await wikilinks.after_node_saved(
                session, node, created=arrival.created, changed=arrival.changed, at=node.updated_at
            )
    except Exception:
        log.exception("Couldn't update the [[links]] of node %s", node_id)


async def _apply_form_safely(session: AsyncSession, arrival: Arrival) -> None:
    """A research form edited on a device: its chunk and radar queries follow (P2-12)."""
    node_id = arrival.row.id
    try:
        async with session.begin_nested():
            await research_forms.apply(session, arrival.row)
            asked = arrival.row.metadata_.get(research_forms.REQUESTED)  # Regenerate (P2-14)
            if asked and research_forms.needs_form(arrival.row, arrival.row.body or ""):
                await queue_job(session, research_forms.job(node_id))
    except Exception:
        log.exception("Couldn't apply the research form of node %s", node_id)


def _rejected(change: Change, reason: str) -> Rejected:
    row_id = change.row.get("id")
    return Rejected(table=change.table, id=None if row_id is None else str(row_id), reason=reason)


def _is_missing_reference(exc: DBAPIError) -> bool:
    return "foreign key" in str(exc.orig)


def _database_reason(exc: DBAPIError) -> str:
    text = str(exc.orig)
    if "foreign key" in text:
        return "It refers to something that doesn't exist on the laptop."
    if "uq_edges_src_dst_type_live" in text:
        return "Those two are already linked that way."
    if "check constraint" in text:
        return "Its values break a rule the database enforces."
    return "The database refused it."


# ---------------------------------------------------------------- pull


async def pull(session: AsyncSession, cursor: int, limit: int) -> tuple[list[PulledRow], int, bool]:
    """Rows with server_seq > cursor across all synced tables, oldest first.

    Returns (changes, new cursor, has_more). Writes to synced tables are serialised by
    the server_seq trigger (migration 0002), so no row can later appear below a cursor
    a client has already been given.
    """
    candidates: list[tuple[int, str, Any]] = []
    for table, spec in TABLES.items():
        model: Any = spec.model
        rows = await session.scalars(
            select(model)
            .where(model.server_seq > cursor)
            .order_by(model.server_seq)
            .limit(limit + 1)
        )
        candidates += [(row.server_seq, table, row) for row in rows]
    candidates.sort(key=lambda item: item[0])

    page = candidates[:limit]
    changes = [PulledRow(table=table, row=TABLES[table].out(row)) for _, table, row in page]
    new_cursor = page[-1][0] if page else cursor
    return changes, new_cursor, len(candidates) > limit
