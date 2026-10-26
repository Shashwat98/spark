"""Suggested links: candidates, the judge, fading and keep/dismiss stats (P2-11, D-077).

Embeddings are made by hand: unit vectors at an angle, so two chunks' cosine similarity
is the cosine of the angle between them. The judge is a mock Ollama.
"""

import json
import math
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.db import get_sessionmaker
from app.models import Chunk, Edge, Job, LinkSuggestion, Node
from app.models.ingest import EMBED_DIM
from app.services import suggestions
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from tests.factories import syncable
from tests.test_pipeline import FakeOllama, ollama, run  # noqa: F401 (fixture)
from tests.test_sync import change, push

MODEL = "nomic-embed-text"


def vector(degrees: float) -> list[float]:
    """A unit vector at this angle: similarity to vector(0) is cos(degrees)."""
    rad = math.radians(degrees)
    return [math.cos(rad), math.sin(rad)] + [0.0] * (EMBED_DIM - 2)


def similar(similarity: float) -> list[float]:
    return vector(math.degrees(math.acos(similarity)))


async def make(
    title: str,
    at: list[float] | None,
    *,
    type: str = "note",
    model: str = MODEL,
    **fields: Any,
) -> uuid.UUID:
    """A node with one content chunk embedded at `at` (None: no chunk)."""
    node = Node(**syncable(type=type, title=title, body=title, metadata_={}, **fields))
    async with get_sessionmaker()() as session, session.begin():
        session.add(node)
        await session.flush()
        if at is not None:
            session.add(
                Chunk(
                    node_id=node.id,
                    kind="content",
                    seq=0,
                    text=f"{title}: a passage about it.",
                    embedding=at,
                    embedding_model=model,
                )
            )
    return node.id


async def candidates_of(node_id: uuid.UUID) -> list[suggestions.Candidate]:
    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        assert node is not None
        return await suggestions.candidates(session, node, MODEL)


def verdicts(*items: tuple[bool, str, str] | tuple[bool, str, str, str]) -> str:
    """A judge answer: (related, type, strength[, reason]) per candidate, in order."""
    return json.dumps(
        {
            "verdicts": [
                {
                    "n": i,
                    "reason": item[3] if len(item) > 3 else f"Shares subject number {i}.",
                    "related": item[0],
                    "type": item[1],
                    "strength": item[2],
                }
                for i, item in enumerate(items, start=1)
            ]
        }
    )


async def suggested_edges() -> list[Edge]:
    async with get_sessionmaker()() as session:
        return list(
            await session.scalars(
                select(Edge).where(Edge.status == "suggested").order_by(Edge.score.desc())
            )
        )


async def judged() -> list[LinkSuggestion]:
    async with get_sessionmaker()() as session:
        return list(
            await session.scalars(select(LinkSuggestion).order_by(LinkSuggestion.similarity.desc()))
        )


# ---------------------------------------------------------------- pure parts


def test_pair_type_and_score() -> None:
    assert suggestions.pair_type("source", "idea") == suggestions.pair_type("idea", "source")
    assert suggestions.pair_type("source", "idea") == "idea-source"
    plain = suggestions.score(0.8, "strong", ("note", "note"))
    research = suggestions.score(0.8, "strong", ("source", "idea"))
    assert research == pytest.approx(plain * 1.25)
    assert suggestions.score(0.8, "weak", ("note", "note")) < suggestions.MIN_SCORE


def test_spread_samples_evenly() -> None:
    assert suggestions.spread([1, 2, 3], 16) == [1, 2, 3]
    assert suggestions.spread(list(range(100)), 4) == [0, 33, 66, 99]
    assert suggestions.spread(list(range(100)), 1) == [0]


# ---------------------------------------------------------------- candidates


async def test_candidates_are_the_nearest_unpaired_nodes() -> None:
    me = await make("Solar sails", vector(0), type="idea")
    close = await make("Photon pressure", similar(0.9), type="source")
    nearish = await make("Laser propulsion", similar(0.7))
    await make("Banana bread", similar(0.2))  # below MIN_SIMILARITY
    await make("Old model", similar(0.95), model="another-embedder")
    await make("No chunks yet", None)

    found = await candidates_of(me)

    assert [c.node_id for c in found] == [close, nearish]
    assert found[0].similarity == pytest.approx(0.9, abs=1e-3)
    assert found[0].type == "source" and found[0].snippet.startswith("Photon pressure")


async def test_candidates_skip_hidden_nodes_and_journal_entries() -> None:
    me = await make("Solar sails", vector(0))
    await make("Archived", similar(0.9), status="archived")
    await make("Radar paper", similar(0.9), type="source", status="suggested")
    await make("Gone", similar(0.9), deleted_at=datetime.now(UTC))
    await make("Tonight", similar(0.9), type="journal_entry", private=True)
    private_note = await make("Private but mine", similar(0.8), private=True)

    found = await candidates_of(me)

    assert [c.node_id for c in found] == [private_note]
    assert found[0].private


async def test_a_pair_with_any_edge_or_verdict_is_never_a_candidate_again() -> None:
    me = await make("Solar sails", vector(0))
    dismissed = await make("Dismissed once", similar(0.9))
    unlinked = await make("Unlinked by hand", similar(0.88))
    judged_before = await make("Judged before", similar(0.86))
    fresh = await make("Fresh", similar(0.8))
    now = datetime.now(UTC)
    async with get_sessionmaker()() as session, session.begin():
        stamps = {"created_at": now, "updated_at": now, "origin_device": "laptop"}
        # Either way round: the dismissed suggestion pointed at me.
        session.add(
            Edge(
                id=uuid.uuid4(),
                src=dismissed,
                dst=me,
                type="relates_to",
                status="dismissed",
                reason="x",
                **stamps,
            )
        )
        session.add(
            Edge(
                id=uuid.uuid4(),
                src=me,
                dst=unlinked,
                type="relates_to",
                status="manual",
                deleted_at=now,
                **stamps,
            )
        )
        session.add(
            LinkSuggestion(
                node_id=judged_before,
                candidate_id=me,
                pair_type="note-note",
                similarity=0.86,
                related=False,
                prompt_name="link_judge",
                prompt_version="v1",
                model="test-model",
            )
        )

    assert [c.node_id for c in await candidates_of(me)] == [fresh]


async def test_candidates_are_capped_and_a_long_document_is_sampled() -> None:
    me = await make("Big PDF", vector(0))
    async with get_sessionmaker()() as session, session.begin():
        for seq in range(1, 40):  # 40 chunks in all, pointing every which way
            session.add(
                Chunk(
                    node_id=me,
                    kind="content",
                    seq=seq,
                    text=f"Part {seq}.",
                    embedding=vector(seq * 9),
                    embedding_model=MODEL,
                )
            )
    others = [await make(f"Neighbour {i}", vector(i * 9 + 2)) for i in range(14)]

    found = await candidates_of(me)

    assert len(found) == suggestions.MAX_CANDIDATES
    assert {c.node_id for c in found} <= set(others)


# ---------------------------------------------------------------- the job


async def test_link_suggest_makes_the_best_related_pairs_suggestions(ollama: FakeOllama) -> None:  # noqa: F811
    me = await make("Solar sails", vector(0), type="idea")
    paper = await make("Photon pressure on thin films", similar(0.8), type="source")
    note = await make("Sail materials", similar(0.82))
    loose = await make("Space in general", similar(0.78))
    nope = await make("Kitchen timer", similar(0.6))
    ollama.answers.append(
        verdicts(
            (True, "relates_to", "strong", "Both look at sail materials."),  # note 0.82
            (True, "extends", "strong", "This measurement backs up your idea."),  # paper 0.8
            (True, "relates_to", "weak"),  # loose 0.78: too weak to suggest
            (False, "relates_to", "weak"),  # nope
        )
    )

    job = await run("link_suggest", me)

    assert job.status == "done", job.error
    assert (job.prompt_name, job.prompt_version, job.model) == ("link_judge", "v1", "test-model")
    assert job.output is not None and job.output == job.output | {
        "candidates": 4,
        "related": 3,
        "suggested": 2,
    }
    first, second = await suggested_edges()
    # idea↔source pairs weigh 1.25×, so the paper beats the closer note.
    assert (first.src, first.dst, first.type) == (paper, me, "extends")  # it builds on the idea
    assert first.reason == "This measurement backs up your idea."
    assert first.score == pytest.approx(0.8 * 1.25, abs=1e-3)
    assert (second.dst, second.type) == (note, "relates_to")
    assert first.origin_device == "laptop"
    assert first.expires_at is not None
    assert first.expires_at - first.created_at == timedelta(days=30)
    assert first.id == suggestions.suggestion_edge_id(paper, me, "extends")

    rows = await judged()
    assert [r.candidate_id for r in rows] == [note, paper, loose, nope]
    assert [r.edge_id is not None for r in rows] == [True, True, False, False]
    assert {(r.prompt_name, r.prompt_version, r.model) for r in rows} == {
        ("link_judge", "v1", "test-model")
    }
    assert rows[1].pair_type == "idea-source" and rows[0].pair_type == "idea-note"
    assert all(r.job_id == job.id for r in rows)

    prompt = ollama.chats[0]["messages"][1]["content"]
    assert "The item (idea): Solar sails" in prompt
    assert "1. (note) Sail materials" in prompt and "4. (note) Kitchen timer" in prompt


async def test_at_most_three_suggestions_per_node(ollama: FakeOllama) -> None:  # noqa: F811
    me = await make("Solar sails", vector(0))
    for i in range(5):
        await make(f"Sail note {i}", similar(0.9 - i * 0.02))
    ollama.answers.append(verdicts(*[(True, "relates_to", "strong")] * 5))

    await run("link_suggest", me)

    assert len(await suggested_edges()) == 3
    assert len(await judged()) == 5


async def test_a_second_run_judges_only_new_pairs(ollama: FakeOllama) -> None:  # noqa: F811
    me = await make("Solar sails", vector(0))
    await make("Sail materials", similar(0.9))
    ollama.answers.append(verdicts((True, "relates_to", "strong")))
    await run("link_suggest", me)

    again = await run("link_suggest", me)

    assert again.output == {"candidates": 0, "suggested": 0}
    assert len(ollama.chats) == 1  # no model call without candidates

    later = await make("Sail coatings", similar(0.85))
    ollama.answers.append(verdicts((True, "relates_to", "strong")))
    third = await run("link_suggest", me)

    assert third.output is not None and third.output["candidates"] == 1
    assert {e.dst for e in await suggested_edges()} >= {later}


async def test_a_judge_that_skips_a_candidate_is_retried_with_the_error(ollama: FakeOllama) -> None:  # noqa: F811
    me = await make("Solar sails", vector(0))
    await make("Sail materials", similar(0.9))
    await make("Sail coatings", similar(0.85))
    ollama.answers += [
        verdicts((True, "relates_to", "strong")),  # only one of two
        verdicts((True, "relates_to", "strong"), (False, "relates_to", "weak")),
    ]

    job = await run("link_suggest", me)

    assert job.status == "done" and job.attempts == 2
    retry = ollama.chats[1]["messages"][1]["content"]
    assert "Judge every numbered item exactly once (1 to 2). Missing: [2]" in retry
    assert len(await suggested_edges()) == 1


async def test_nothing_to_suggest_for_journal_entries_or_deleted_nodes(ollama: FakeOllama) -> None:  # noqa: F811
    entry = await make("Tonight", vector(0), type="journal_entry", private=True)
    await make("Sail materials", similar(0.9))

    job = await run("link_suggest", entry)

    assert job.output == {"skipped": "not suggestable"} and ollama.chats == []


async def test_a_manual_link_made_while_judging_wins(ollama: FakeOllama) -> None:  # noqa: F811
    me = await make("Solar sails", vector(0))
    other = await make("Sail materials", similar(0.9))
    async with get_sessionmaker()() as session:
        node = await session.get(Node, me)
        assert node is not None
        found = await suggestions.candidates(session, node, MODEL)
    now = datetime.now(UTC)
    async with get_sessionmaker()() as session, session.begin():
        session.add(
            Edge(
                id=uuid.uuid4(), src=other, dst=me, type="relates_to", status="manual",
                created_at=now, updated_at=now, origin_device="phone",
            )
        )  # fmt: skip
    verdict = suggestions.Verdict(found[0], True, "relates_to", "strong", "Same sails.")
    prompt = {"prompt_name": "link_judge", "prompt_version": "v1", "model": "m"}
    async with get_sessionmaker()() as session, session.begin():
        node = await session.get(Node, me)
        assert node is not None
        made = await suggestions.save_verdicts(session, node, [verdict], prompt, None)

    assert made == [] and await suggested_edges() == [] and await judged() == []


# ---------------------------------------------------------------- queueing


async def test_embedding_a_node_queues_its_link_suggestions(ollama: FakeOllama) -> None:  # noqa: F811
    me = await make("Solar sails", None)
    async with get_sessionmaker()() as session, session.begin():
        session.add(Chunk(node_id=me, kind="content", seq=0, text="Sails."))

    await run("embed_node", me)

    async with get_sessionmaker()() as session:
        kinds = (
            await session.scalars(select(Job.dedupe_key).where(Job.kind == "link_suggest"))
        ).all()
    assert kinds == [f"link_suggest:{me}"]


async def test_the_sweep_queues_embedded_nodes_once() -> None:
    embedded = await make("Solar sails", vector(0))
    await make("Not embedded", None)
    await make("Tonight", vector(0), type="journal_entry")

    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {"link_suggest": HANDLERS["link_suggest"]})
    assert await worker.sweep() == 1
    assert await worker.sweep() == 0  # already queued
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(update(Job).values(status="done"))
    assert await worker.sweep() == 0  # it ran once; embedding again queues it, not the sweep
    await worker.close()
    async with get_sessionmaker()() as session:
        job = await session.scalar(select(Job))
    assert job is not None and job.input == {"node_id": str(embedded)}


# ---------------------------------------------------------------- stats


async def make_suggestions(ollama: FakeOllama, count: int, **fields: Any) -> list[Edge]:  # noqa: F811
    me = await make("Solar sails", vector(0), type="idea")
    for i in range(count):
        await make(f"Paper {i}", similar(0.9 - i * 0.01), type="source")
    await make("Unrelated", similar(0.6))
    ollama.answers.append(
        verdicts(*[(True, "relates_to", "strong")] * count, (False, "relates_to", "weak"))
    )
    await run("link_suggest", me)
    return await suggested_edges()


async def test_stats_count_keeps_dismissals_fades_and_undo(
    auth_client: AsyncClient,
    ollama: FakeOllama,  # noqa: F811
) -> None:
    keep, dismiss, fade = await make_suggestions(ollama, 3)
    assert (await auth_client.post(f"/api/edges/{keep.id}/keep")).status_code == 200
    assert (await auth_client.post(f"/api/edges/{dismiss.id}/dismiss")).status_code == 200
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(
            update(Edge)
            .where(Edge.id == fade.id)
            .values(expires_at=datetime.now(UTC) - timedelta(minutes=1))
        )

    response = await auth_client.get("/api/links/stats")

    assert response.status_code == 200
    rows = response.json()["rows"]
    by_type = {r["pair_type"]: r for r in rows}
    assert by_type["idea-source"] == {
        "pair_type": "idea-source",
        "prompt_name": "link_judge",
        "prompt_version": "v1",
        "model": "test-model",
        "judged": 3,
        "related": 3,
        "suggested": 3,
        "kept": 1,
        "dismissed": 1,
        "faded": 1,
        "waiting": 0,
        "removed": 0,
        "keep_rate": 0.5,
    }
    assert by_type["idea-note"]["judged"] == 1 and by_type["idea-note"]["keep_rate"] is None

    # Undo of the dismissal: back to waiting, and the keep rate follows.
    await auth_client.patch(f"/api/edges/{dismiss.id}", json={"status": "suggested"})
    [row] = [
        r
        for r in (await auth_client.get("/api/links/stats")).json()["rows"]
        if r["pair_type"] == "idea-source"
    ]
    assert (row["dismissed"], row["waiting"], row["keep_rate"]) == (0, 1, 1.0)


async def test_stats_count_a_dismissal_that_arrives_by_sync(
    auth_client: AsyncClient,
    ollama: FakeOllama,  # noqa: F811
) -> None:
    [edge] = await make_suggestions(ollama, 1)
    later = (datetime.now(UTC) + timedelta(minutes=1)).isoformat()
    row = {
        "id": str(edge.id),
        "src": str(edge.src),
        "dst": str(edge.dst),
        "type": edge.type,
        "status": "dismissed",
        "created_at": edge.created_at.isoformat(),
        "updated_at": later,
        "origin_device": "phone",
    }

    result = await push(auth_client, change("edges", row))

    assert result["accepted"] == [str(edge.id)]
    [stats] = [
        r for r in (await auth_client.get("/api/links/stats")).json()["rows"] if r["suggested"]
    ]
    assert (stats["dismissed"], stats["keep_rate"]) == (1, 0.0)


async def test_stats_need_sign_in(client: AsyncClient) -> None:
    assert (await client.get("/api/links/stats")).status_code == 401
