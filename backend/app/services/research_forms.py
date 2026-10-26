"""Research forms of ideas (P2-12, ARCHITECTURE §8, D-078).

An idea's casual wording and a paper's abstract don't embed close together, so each idea
gets a rewrite in research language: its core question, technical terms, likely subfields
and a few search queries. The form lives in `nodes.metadata.research_form`, so it syncs to
the phone and shows offline (SCREENS §4.8, §6.5). Two things are derived from it on the
laptop and always mirror it:

- one `research_form` chunk (seq 0), embedded, which linking (P2-11) and the radar
  (P2-13) match against;
- the idea's active `radar_queries`, one per query. A query no longer in the form is
  deactivated (kept, with when it last ran); a new one is added.

Spark writes a form (`written_by: "spark"`) when an idea has none, when the idea's text
changed since Spark's form was written, or when the person asked for a new one
("Regenerate", `metadata.research_form_requested`, P2-14). A form the person edited
(`written_by: "you"`) is theirs: Spark never replaces it on its own. A device's edit arrives by sync
(`accept_edit`), and its chunk and queries are applied in the same push. Nothing here
calls a model; the worker's `research_form` job does (app/worker/tasks/research_form.py).
"""

import hashlib
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Text, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chunk, Job, Node, RadarQuery
from app.models.jobs import PRIORITY_BACKGROUND, PRIORITY_POST_SYNC
from app.schemas.research_forms import DeviceForm, distinct
from app.services import jobs as queue

KEY = "research_form"
# "Regenerate" on a device (P2-14): Spark writes a new form when this syncs, even over the
# person's own, then drops the flag.
REQUESTED = "research_form_requested"


def fields_of(form: dict[str, Any] | None) -> dict[str, Any] | None:
    if not form:
        return None
    return {k: form.get(k) for k in ("core_question", "terms", "subfields", "queries")}


def accept_edit(current: dict[str, Any], edit: DeviceForm | None, at: datetime) -> dict[str, Any]:
    """The node's metadata after a device's push: a changed form marked as the person's
    becomes theirs; Spark's form echoed back (or nothing) changes nothing."""
    if edit is None or edit.written_by != "you":
        return current
    fields = edit.model_dump(include={"core_question", "terms", "subfields", "queries"})
    stored = current.get(KEY)
    if stored and stored.get("written_by") == "you" and fields_of(stored) == fields:
        return current
    return current | {KEY: fields | {"written_by": "you", "at": at.isoformat()}}


def accept_request(current: dict[str, Any], requested: bool | None) -> dict[str, Any]:
    """A device's "Regenerate" (True), or its Undo (False); None leaves things as they are."""
    if requested is None or bool(current.get(REQUESTED)) == requested:
        return current
    if requested:
        return current | {REQUESTED: True}
    return {k: v for k, v in current.items() if k != REQUESTED}


def form_text(form: dict[str, Any]) -> str:
    """The chunk that's embedded: the form read as a short abstract."""
    parts = [str(form["core_question"]).strip()]
    if form.get("terms"):
        parts.append("Technical terms: " + ", ".join(form["terms"]) + ".")
    if form.get("subfields"):
        parts.append("Subfields: " + ", ".join(form["subfields"]) + ".")
    return "\n\n".join(parts)


def source_sha(text: str) -> str:
    """What a Spark form was written from, so a changed idea gets a new one."""
    return hashlib.sha256(text.encode()).hexdigest()


def needs_form(node: Node, text: str) -> bool:
    """An idea with text needs a form from Spark: it has none, or Spark's is out of date."""
    if node.type != "idea" or node.deleted_at is not None or not text.strip():
        return False
    form = node.metadata_.get(KEY)
    if not form or node.metadata_.get(REQUESTED):
        return True
    return bool(form.get("written_by") == "spark" and form.get("source_sha") != source_sha(text))


def job(node_id: uuid.UUID) -> queue.JobSpec:
    return queue.JobSpec(
        "research_form", {"node_id": str(node_id)}, PRIORITY_BACKGROUND, f"research_form:{node_id}"
    )


async def apply(session: AsyncSession, node: Node) -> bool:
    """Make the idea's research-form chunk and radar queries match its form. Returns True
    when the chunk changed (and an embedding was queued)."""
    form = node.metadata_.get(KEY) if node.type == "idea" and node.deleted_at is None else None
    wanted = distinct([q.strip() for q in form.get("queries", []) if q.strip()]) if form else []

    active = list(
        await session.scalars(
            select(RadarQuery).where(RadarQuery.idea_node_id == node.id, RadarQuery.active)
        )
    )
    for row in active:
        if row.query not in wanted:
            row.active = False
    have = {row.query for row in active}
    for query in wanted:
        if query not in have:
            session.add(RadarQuery(idea_node_id=node.id, query=query))

    current = await session.scalar(
        select(Chunk).where(Chunk.node_id == node.id, Chunk.kind == "research_form")
    )
    text = form_text(form) if form else None
    if current is not None and current.text == text:
        return False
    await session.execute(
        delete(Chunk).where(Chunk.node_id == node.id, Chunk.kind == "research_form")
    )
    if text is None:
        return False
    session.add(
        Chunk(
            node_id=node.id,
            kind="research_form",
            seq=0,
            text=text,
            token_count=max(1, len(text) // 4),
        )
    )
    await session.flush()
    await queue.enqueue(
        session,
        queue.JobSpec(
            "embed_node", {"node_id": str(node.id)}, PRIORITY_POST_SYNC, f"embed_node:{node.id}"
        ),
    )
    return True


async def sweep(session: AsyncSession) -> int:
    """Queue a form for ideas that have none and never had a job for one (ideas from before
    P2-12, or a lost job). Returns how many were queued."""
    never_tried = (
        select(Node.id)
        .where(
            Node.deleted_at.is_(None),
            Node.type == "idea",
            Node.metadata_[KEY].is_(None) | (func.jsonb_typeof(Node.metadata_[KEY]) == "null"),
            func.coalesce(Node.body, "") != "",
            ~select(Job.id)
            .where(Job.dedupe_key == func.concat("research_form:", func.cast(Node.id, Text)))
            .exists(),
        )
        .order_by(Node.created_at)
    )
    queued = 0
    for node_id in await session.scalars(never_tried):
        queued += await queue.enqueue(session, job(node_id)) is not None
    return queued


def stamp(fields: dict[str, Any], text: str, prompt: dict[str, str | None]) -> dict[str, Any]:
    """A form Spark wrote, with what it was written from and how."""
    return fields | {
        "written_by": "spark",
        "source_sha": source_sha(text),
        "prompt": f"{prompt['prompt_name']} {prompt['prompt_version']}",
        "model": prompt["model"],
        "at": datetime.now(UTC).isoformat(),
    }
