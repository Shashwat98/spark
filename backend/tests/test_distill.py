"""Distill to brain (P2-20, D-086): a synced request, proposals as suggested nodes, keep and
undo through sync. Ollama is a fake that answers JSON."""

import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import ValidationError
from sqlalchemy import select

from app.db import get_sessionmaker
from app.models import Chunk, Edge, Job, Node
from app.models.ingest import EMBED_DIM
from app.services import jobs as queue
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from app.worker.tasks.distill_journal import Distillation, checked_against
from tests.api import new_id
from tests.factories import syncable
from tests.test_pipeline import FakeOllama, ollama
from tests.test_sync import at, change, pull, push

__all__ = ["ollama"]  # the fixture

ENTRY = "Couldn't sleep, so I sketched the magnetic sail again. Maybe start with a tiny coil."
COIL = {
    "type": "idea",
    "title": "Build a tiny test coil",
    "body": "Start the magnetic sail with a small coil and a fan, to feel the force at all.",
    "links": [1],
}
FEAR = {
    "type": "note",
    "title": "Drawing has no failure in it",
    "body": "Sketching feels safe because nothing can fail on paper; building means finding out.",
    "links": [],
}


def later(seconds: int) -> str:
    return (datetime.now(UTC) + timedelta(seconds=seconds)).isoformat()


async def run_queued(kind: str) -> None:
    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {kind: HANDLERS[kind]})
    while await worker.run_once():
        pass
    await worker.close()


async def sail_note() -> uuid.UUID:
    """A note in the brain, embedded where the fake embedder puts everything."""
    node = Node(**syncable(type="note", title="Magnetic sail at L1", body="x", metadata_={}))
    async with get_sessionmaker()() as session, session.begin():
        session.add(node)
        await session.flush()
        session.add(
            Chunk(
                node_id=node.id,
                kind="content",
                seq=0,
                text="A magnetic sail rides the solar wind.",
                token_count=8,
                embedding=[1.0] + [0.0] * (EMBED_DIM - 1),
                embedding_model="nomic-embed-text",
            )
        )
    return node.id


async def request(client: AsyncClient, body: str = ENTRY) -> tuple[str, str]:
    """An entry written and Distill asked for, offline, then synced together."""
    entry = {
        "id": new_id(),
        "type": "journal_entry",
        "title": "Night, 27 Oct",
        "body": body,
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    }
    event = {
        "id": new_id(),
        "kind": "distill_requested",
        "node_id": entry["id"],
        "ts": at(1),
        "created_at": at(1),
        "updated_at": at(1),
        "origin_device": "phone",
    }
    result = await push(client, change("nodes", entry), change("events", event))
    assert result["rejected"] == []
    return entry["id"], event["id"]


async def rows(model: Any, *where: Any) -> list[Any]:
    async with get_sessionmaker()() as session:
        return list(await session.scalars(select(model).where(*where)))


async def test_an_offline_request_brings_back_proposals_after_it_syncs(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    sail = await sail_note()
    ollama.answers = [json.dumps({"proposals": [COIL, FEAR]})]
    entry_id, event_id = await request(auth_client)
    assert [j.kind for j in await rows(Job, Job.kind == "distill_journal")] == ["distill_journal"]

    await run_queued("distill_journal")

    proposals = await rows(Node, Node.status == "suggested")
    assert sorted(p.title for p in proposals) == [COIL["title"], FEAR["title"]]
    coil = next(p for p in proposals if p.title == COIL["title"])
    assert (coil.type, coil.body, coil.private) == ("idea", COIL["body"], False)
    assert coil.metadata_["distill"]["entry_id"] == entry_id
    assert coil.metadata_["processed"] is False
    edges = {(e.src, e.dst, e.type, e.status) for e in await rows(Edge)}
    assert (coil.id, uuid.UUID(entry_id), "derived_from", "suggested") in edges
    assert (coil.id, sail, "relates_to", "suggested") in edges
    assert len(edges) == 3  # FEAR links only to the entry

    [entry] = await rows(Node, Node.id == uuid.UUID(entry_id))
    assert entry.metadata_["distill"]["event_id"] == event_id
    assert entry.metadata_["distill"]["proposals"] == 2
    prompt = ollama.chats[0]["messages"][1]["content"]
    assert ENTRY in prompt and "1. note: Magnetic sail at L1" in prompt
    [job] = await rows(Job, Job.kind == "distill_journal")
    assert (job.prompt_name, job.prompt_version, job.model) == (
        "distill_journal",
        "v1",
        "test-model",
    )

    pulled = {(c["table"], c["row"]["id"]) for c in (await pull(auth_client))["changes"]}
    assert ("nodes", str(coil.id)) in pulled  # they reach the phone

    # A proposal waiting to be kept isn't read; the sweep leaves it alone too.
    async with get_sessionmaker()() as session, session.begin():
        await queue.sweep_unprocessed(session)
    assert not [
        j for j in await rows(Job, Job.kind == "ingest_node") if j.input["node_id"] == str(coil.id)
    ]


async def test_keep_reads_it_and_undo_puts_it_back(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = [json.dumps({"proposals": [{**COIL, "links": []}]})]
    await request(auth_client)
    await run_queued("distill_journal")
    [coil] = await rows(Node, Node.status == "suggested")
    row = {
        "id": str(coil.id),
        "type": "note",  # changed in Edit
        "title": "A tiny coil first",
        "body": coil.body,
        "created_at": coil.created_at.isoformat(),
        "updated_at": later(5),
        "origin_device": "phone",
    }

    kept = await push(auth_client, change("nodes", row | {"status": "active"}))
    assert kept["rejected"] == []
    [node] = await rows(Node, Node.id == coil.id)
    assert (node.status, node.type, node.title, node.private) == (
        "active",
        "note",
        "A tiny coil first",
        False,
    )
    ingest = [
        j for j in await rows(Job, Job.kind == "ingest_node") if j.input["node_id"] == str(coil.id)
    ]
    assert len(ingest) == 1  # kept: now it's read like any capture

    undone = await push(
        auth_client, change("nodes", row | {"status": "suggested", "updated_at": later(6)})
    )
    assert undone["rejected"] == []
    [node] = await rows(Node, Node.id == coil.id)
    assert node.status == "suggested"


async def test_nothing_worth_keeping_still_answers_the_request(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = [json.dumps({"proposals": []})]
    entry_id, _ = await request(auth_client)
    await run_queued("distill_journal")

    assert await rows(Node, Node.status == "suggested") == []
    [entry] = await rows(Node, Node.id == uuid.UUID(entry_id))
    assert entry.metadata_["distill"]["proposals"] == 0


async def test_links_to_items_it_wasnt_offered_are_retried(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = [
        json.dumps({"proposals": [{**COIL, "links": [3]}]}),
        json.dumps({"proposals": [{**COIL, "links": []}]}),
    ]
    await request(auth_client)
    await run_queued("distill_journal")

    assert "links must be items none" in ollama.chats[1]["messages"][1]["content"]
    assert [n.title for n in await rows(Node, Node.status == "suggested")] == [COIL["title"]]


async def test_an_answered_request_isnt_run_again(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    ollama.answers = [json.dumps({"proposals": [FEAR]})]
    entry_id, event_id = await request(auth_client)
    await run_queued("distill_journal")
    async with get_sessionmaker()() as session, session.begin():
        await queue.enqueue(
            session,
            queue.JobSpec("distill_journal", {"event_id": event_id, "node_id": entry_id}),
        )
    await run_queued("distill_journal")

    assert len(ollama.chats) == 1
    assert len(await rows(Node, Node.status == "suggested")) == 1


def test_proposals_are_short_and_distinct() -> None:
    Distillation(proposals=[COIL, FEAR])
    with pytest.raises(ValidationError):
        Distillation(proposals=[{**FEAR, "body": "Line one.\nLine two."}])
    with pytest.raises(ValidationError):
        Distillation(proposals=[{**FEAR, "body": "word " * 60}])
    with pytest.raises(ValidationError):
        Distillation(proposals=[FEAR, FEAR])
    with pytest.raises(ValidationError):
        Distillation(proposals=[FEAR] * 6)
    with pytest.raises(ValidationError):
        checked_against(1)(proposals=[{**COIL, "links": [2]}])
