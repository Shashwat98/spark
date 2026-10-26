"""Research forms of ideas (P2-12, D-078). The model is a mock Ollama."""

import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select, update

from app.db import get_sessionmaker
from app.models import Chunk, Job, Node, RadarQuery
from app.services import research_forms
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from tests.factories import syncable
from tests.test_pipeline import FakeOllama, ollama, run  # noqa: F401 (fixture)
from tests.test_sync import change, push

IDEA = "Sail plus ion drive\n\nA solar sail could carry a tiny ion thruster for station-keeping."


def answer(**fields: Any) -> str:
    form = {
        "core_question": "Can a solar sail carry an ion thruster for precise station-keeping?",
        "terms": ["solar sail", "ion thruster", "station-keeping", "specific impulse", "xenon"],
        "subfields": ["spacecraft propulsion"],
        "queries": ["solar sail ion thruster hybrid", "electric propulsion station keeping"],
    }
    return json.dumps(form | fields)


async def make_idea(body: str = IDEA, **fields: Any) -> uuid.UUID:
    values = {"type": "idea", "title": body.split("\n")[0], "body": body, "metadata_": {}} | fields
    node = Node(**syncable(**values))
    async with get_sessionmaker()() as session, session.begin():
        session.add(node)
    return node.id


async def load(node_id: uuid.UUID) -> Node:
    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        assert node is not None
        return node


async def queries(node_id: uuid.UUID) -> dict[str, bool]:
    async with get_sessionmaker()() as session:
        rows = await session.scalars(select(RadarQuery).where(RadarQuery.idea_node_id == node_id))
        return {r.query: r.active for r in rows}


async def form_chunk(node_id: uuid.UUID) -> Chunk | None:
    async with get_sessionmaker()() as session:
        return await session.scalar(
            select(Chunk).where(Chunk.node_id == node_id, Chunk.kind == "research_form")
        )


async def queued(kind: str) -> list[dict[str, Any]]:
    async with get_sessionmaker()() as session:
        rows = await session.scalars(select(Job).where(Job.kind == kind, Job.status == "queued"))
        return [dict(r.input) for r in rows]


async def write_form(ollama: FakeOllama, node_id: uuid.UUID, **fields: Any) -> Job:  # noqa: F811
    ollama.answers.append(answer(**fields))
    return await run("research_form", node_id)


# ---------------------------------------------------------------- pure parts


def test_form_text_reads_like_an_abstract() -> None:
    text = research_forms.form_text(
        {
            "core_question": "Can sails steer?",
            "terms": ["solar sail", "attitude"],
            "subfields": ["astrodynamics"],
        }
    )
    assert (
        text
        == "Can sails steer?\n\nTechnical terms: solar sail, attitude.\n\nSubfields: astrodynamics."
    )


async def test_only_ideas_with_text_need_a_form() -> None:
    idea = await load(await make_idea())
    note = await load(await make_idea(type="note"))

    assert research_forms.needs_form(idea, IDEA)
    assert not research_forms.needs_form(idea, "  ")
    assert not research_forms.needs_form(note, IDEA)

    idea.metadata_ = {
        "research_form": {"written_by": "spark", "source_sha": research_forms.source_sha(IDEA)}
    }
    assert not research_forms.needs_form(idea, IDEA)
    assert research_forms.needs_form(idea, IDEA + " Edited.")
    idea.metadata_ = {"research_form": {"written_by": "you"}}
    assert not research_forms.needs_form(idea, IDEA + " Edited.")  # the person's stays


# ---------------------------------------------------------------- the job


async def test_chunking_an_idea_queues_its_form_and_the_job_writes_it(ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea()
    await run("chunk_node", idea)
    assert await queued("research_form") == [{"node_id": str(idea)}]

    await write_form(ollama, idea)  # runs the queued job; the one it adds finds nothing to do

    async with get_sessionmaker()() as session:
        jobs = list(await session.scalars(select(Job).where(Job.kind == "research_form")))
    [job] = [j for j in jobs if j.prompt_name]
    assert job.status == "done", job.error
    assert (job.prompt_name, job.prompt_version, job.model) == ("research_form", "v1", "test-model")
    form = (await load(idea)).metadata_["research_form"]
    assert form["written_by"] == "spark"
    assert form["terms"][0] == "solar sail" and len(form["terms"]) == 5
    assert form["source_sha"] == research_forms.source_sha(IDEA)
    assert (form["prompt"], form["model"]) == ("research_form v1", "test-model")
    chunk = await form_chunk(idea)
    assert chunk is not None and chunk.text.startswith("Can a solar sail carry an ion thruster")
    assert chunk.embedding is None and {"node_id": str(idea)} in await queued("embed_node")
    assert await queries(idea) == {
        "solar sail ion thruster hybrid": True,
        "electric propulsion station keeping": True,
    }
    prompt = ollama.chats[0]["messages"][1]["content"]
    assert "Idea: Sail plus ion drive" in prompt and "station-keeping" in prompt


async def test_a_form_that_breaks_the_rules_is_retried_with_the_error(ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea()
    ollama.answers += [answer(terms=["sail", "ion", "xenon"], queries=["sails"]), answer()]

    job = await run("research_form", idea)

    assert job.status == "done" and job.attempts == 2
    retry = ollama.chats[1]["messages"][1]["content"]
    assert "terms" in retry and "queries" in retry


async def test_the_same_idea_isnt_written_twice(ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea()
    await write_form(ollama, idea)

    again = await run("research_form", idea)

    assert again.output == {"skipped": "not needed"} and len(ollama.chats) == 1


async def test_a_changed_idea_gets_a_new_form_and_spark_s_old_queries_retire(
    ollama: FakeOllama,  # noqa: F811
) -> None:
    idea = await make_idea()
    await write_form(ollama, idea)
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(
            update(Node)
            .where(Node.id == idea)
            .values(body=IDEA + " Maybe krypton instead of xenon.")
        )
    await run("chunk_node", idea)
    assert {"node_id": str(idea)} in await queued("research_form")

    await write_form(
        ollama, idea, queries=["solar sail ion thruster hybrid", "krypton ion thruster performance"]
    )

    assert await queries(idea) == {
        "solar sail ion thruster hybrid": True,  # still wanted: the same row stays
        "electric propulsion station keeping": False,  # retired, kept for its history
        "krypton ion thruster performance": True,
    }


async def test_an_idea_that_becomes_a_note_drops_its_chunk_and_queries(ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea()
    await write_form(ollama, idea)
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(update(Node).where(Node.id == idea).values(type="note"))

    await run("chunk_node", idea)

    assert await form_chunk(idea) is None
    assert set((await queries(idea)).values()) == {False}
    assert "research_form" in (await load(idea)).metadata_  # kept, in case it's an idea again


async def test_a_private_idea_gets_a_form_written_locally(ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea(private=True)

    job = await write_form(ollama, idea)

    assert job.status == "done"
    assert all(await queries(idea))  # the owner's choice: queries may go to the radar


async def test_the_sweep_queues_ideas_without_a_form_once(ollama: FakeOllama) -> None:  # noqa: F811
    waiting = await make_idea()
    done = await make_idea("Another idea\n\nSomething else entirely.")
    await write_form(ollama, done)
    await make_idea(type="note")
    await make_idea("", title="Just a title")

    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {"research_form": HANDLERS["research_form"]})
    assert await worker.sweep() == 1
    assert await worker.sweep() == 0
    await worker.close()
    assert await queued("research_form") == [{"node_id": str(waiting)}]


# ---------------------------------------------------------------- edits from a device


def node_row(node: Node, minutes: int = 1, **fields: Any) -> dict[str, Any]:
    return {
        "id": str(node.id),
        "type": node.type,
        "title": node.title,
        "body": node.body,
        "metadata": node.metadata_,
        "created_at": node.created_at.isoformat(),
        "updated_at": (datetime.now(UTC) + timedelta(minutes=minutes)).isoformat(),
        "origin_device": "phone",
    } | fields


async def test_a_form_edited_on_a_device_becomes_the_persons(
    auth_client: AsyncClient,
    ollama: FakeOllama,  # noqa: F811
) -> None:
    idea = await make_idea()
    await write_form(ollama, idea)
    node = await load(idea)
    mine = node.metadata_["research_form"] | {
        "written_by": "you",
        "terms": ["solar sail", "ion thruster", "orbit raising"],
        "queries": ["solar sail ion thruster hybrid", "sail orbit raising with ion engine"],
    }

    result = await push(
        auth_client, change("nodes", node_row(node, metadata={"research_form": mine}))
    )

    assert result["rejected"] == []
    form = (await load(idea)).metadata_["research_form"]
    assert form["written_by"] == "you" and form["terms"][-1] == "orbit raising"
    assert "source_sha" not in form and "model" not in form  # no longer Spark's
    chunk = await form_chunk(idea)
    assert chunk is not None and "orbit raising" in chunk.text and chunk.embedding is None
    assert await queries(idea) == {
        "solar sail ion thruster hybrid": True,
        "electric propulsion station keeping": False,
        "sail orbit raising with ion engine": True,
    }

    # Editing the idea afterwards doesn't bring Spark back over the person's form.
    await push(
        auth_client, change("nodes", node_row(await load(idea), minutes=2, body=IDEA + " More."))
    )
    await run("chunk_node", idea)
    assert await queued("research_form") == []


async def test_spark_s_form_echoed_back_by_a_device_changes_nothing(
    auth_client: AsyncClient,
    ollama: FakeOllama,  # noqa: F811
) -> None:
    idea = await make_idea()
    await write_form(ollama, idea)
    node = await load(idea)
    tampered = node.metadata_["research_form"] | {"terms": ["something else"] * 1}

    await push(
        auth_client,
        change(
            "nodes",
            node_row(node, title="Sail plus ion drive!", metadata={"research_form": tampered}),
        ),
    )

    after = await load(idea)
    assert after.title == "Sail plus ion drive!"
    assert after.metadata_["research_form"] == node.metadata_["research_form"]


async def test_regenerate_from_a_device_brings_a_new_form_from_spark(
    auth_client: AsyncClient,
    ollama: FakeOllama,  # noqa: F811
) -> None:
    idea = await make_idea()
    await write_form(ollama, idea)
    node = await load(idea)
    mine = node.metadata_["research_form"] | {"written_by": "you", "terms": ["mine"]}
    await push(auth_client, change("nodes", node_row(node, metadata={"research_form": mine})))

    # Regenerate, then its Undo, then Regenerate again.
    asked = node_row(await load(idea), minutes=2, metadata={"research_form_requested": True})
    await push(auth_client, change("nodes", asked))
    assert (await load(idea)).metadata_["research_form_requested"] is True
    assert {"node_id": str(idea)} in await queued("research_form")
    undo = node_row(await load(idea), minutes=3, metadata={"research_form_requested": False})
    await push(auth_client, change("nodes", undo))
    assert "research_form_requested" not in (await load(idea)).metadata_
    again = node_row(await load(idea), minutes=4, metadata={"research_form_requested": True})
    await push(auth_client, change("nodes", again))

    await write_form(
        ollama, idea, terms=["solar sail", "ion thruster", "xenon", "krypton", "fresh"]
    )

    metadata = (await load(idea)).metadata_
    assert metadata["research_form"]["written_by"] == "spark"
    assert metadata["research_form"]["terms"][-1] == "fresh"
    assert "research_form_requested" not in metadata
