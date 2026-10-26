"""Chunks, summaries and embeddings (P2-08, D-074). Ollama is a mock transport."""

import json
import uuid
from collections.abc import Iterator
from typing import Any

import httpx2
import pytest
from sqlalchemy import select, update

from app.config import get_settings
from app.db import get_sessionmaker
from app.llm import client
from app.models import Chunk, Extract, Job, Node
from app.models.ingest import EMBED_DIM
from app.services import jobs as queue
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from app.worker.tasks import summarise_node as summarise_module
from tests.factories import syncable


def sentence(i: int) -> str:
    return f"Sentence {i} explains how ion thrusters trade thrust for efficiency in space."


def long_body(sentences: int = 160) -> str:
    paragraphs = [
        " ".join(sentence(i) for i in range(start, min(start + 6, sentences)))
        for start in range(0, sentences, 6)
    ]
    return "# Ion drives\n\n" + "\n\n".join(paragraphs)


class FakeOllama:
    """Chat answers come from `answers` (else a summary that names the prompt); embeddings
    are a fixed vector per input. Every request is recorded."""

    def __init__(self) -> None:
        self.chats: list[dict[str, Any]] = []
        self.embeds: list[list[str]] = []
        self.answers: list[str] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if request.url.path.endswith("/embeddings"):
            self.embeds.append(body["input"])
            data = [
                {"object": "embedding", "index": i, "embedding": [1.0] + [0.0] * (EMBED_DIM - 1)}
                for i in range(len(body["input"]))
            ]
            listing = {"object": "list", "model": body["model"], "data": data}
            return httpx2.Response(200, json=listing)
        self.chats.append(body)
        reduce = "Summaries of its parts" in body["messages"][1]["content"]
        content = (
            self.answers.pop(0)
            if self.answers
            else json.dumps(
                {"summary": "The whole document, briefly." if reduce else "This part, briefly."}
            )
        )
        return httpx2.Response(
            200,
            json={
                "id": "x",
                "object": "chat.completion",
                "created": 0,
                "model": body["model"],
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": content},
                        "finish_reason": "stop",
                    }
                ],
            },
        )


@pytest.fixture
def ollama(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeOllama]:
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("EMBED_MODEL", "nomic-embed-text")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
    get_settings.cache_clear()
    fake = FakeOllama()
    client.use_transport(httpx2.MockTransport(fake))
    yield fake
    client.use_transport(None)
    monkeypatch.undo()
    get_settings.cache_clear()


async def make_node(body: str | None, **fields: Any) -> uuid.UUID:
    values = {"type": "idea", "title": "Ion drives", "body": body, "metadata_": {}} | fields
    node = Node(**syncable(**values))
    async with get_sessionmaker()() as session, session.begin():
        session.add(node)
    return node.id


async def run(kind: str, node_id: uuid.UUID) -> Job:
    async with get_sessionmaker()() as session, session.begin():
        await queue.enqueue(session, queue.JobSpec(kind, {"node_id": str(node_id)}))

    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {kind: HANDLERS[kind]})
    while await worker.run_once():
        pass
    await worker.close()
    async with get_sessionmaker()() as session:
        job = await session.scalar(
            select(Job).where(Job.kind == kind).order_by(Job.created_at.desc())
        )
        assert job is not None
        return job


async def chunks_of(node_id: uuid.UUID, kind: str = "content") -> list[Chunk]:
    async with get_sessionmaker()() as session:
        return list(
            await session.scalars(
                select(Chunk)
                .where(Chunk.node_id == node_id, Chunk.kind == kind)
                .order_by(Chunk.seq)
            )
        )


async def node_of(node_id: uuid.UUID) -> Node:
    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        assert node is not None
        return node


async def queued() -> list[str]:
    async with get_sessionmaker()() as session:
        return sorted(await session.scalars(select(Job.kind).where(Job.status == "queued")))


# ---------------------------------------------------------------- chunk_node


async def test_a_long_note_is_chunked_and_queued_for_embedding_and_summary() -> None:
    node_id = await make_node(long_body(), type="note")

    job = await run("chunk_node", node_id)

    chunks = await chunks_of(node_id)
    assert job.output == {"chunks": len(chunks), "tokens": sum(c.token_count or 0 for c in chunks)}
    assert len(chunks) > 2 and [c.seq for c in chunks] == list(range(len(chunks)))
    assert all(c.locator == {"heading_path": ["Ion drives"]} for c in chunks)
    assert all(c.embedding is None and c.summary is None for c in chunks)
    assert (await node_of(node_id)).metadata_["chunked"]["count"] == len(chunks)
    assert await queued() == ["embed_node", "summarise_node"]


async def test_a_short_note_is_one_chunk_and_needs_no_summary() -> None:
    node_id = await make_node("Sails pushed by lasers.", type="note")

    await run("chunk_node", node_id)

    [only] = await chunks_of(node_id)
    assert only.text == "Sails pushed by lasers."
    assert await queued() == ["embed_node"]


async def test_the_same_text_isnt_chunked_again() -> None:
    node_id = await make_node(long_body())
    await run("chunk_node", node_id)
    first = [c.id for c in await chunks_of(node_id)]

    job = await run("chunk_node", node_id)

    assert job.output is not None and job.output["skipped"] == "unchanged"
    assert [c.id for c in await chunks_of(node_id)] == first


async def test_new_text_replaces_the_chunks_and_the_old_summary() -> None:
    # The idea's research form (P2-12) is the person's here, so nothing rewrites it.
    form = {
        "core_question": "Kept?",
        "terms": [],
        "subfields": [],
        "queries": [],
        "written_by": "you",
    }
    node_id = await make_node(long_body(), metadata_={"research_form": form})
    await run("chunk_node", node_id)
    async with get_sessionmaker()() as session, session.begin():
        session.add(Chunk(node_id=node_id, kind="summary", seq=0, text="Old summary."))
        await session.execute(
            update(Node).where(Node.id == node_id).values(body="Now just one line.")
        )

    await run("chunk_node", node_id)

    assert [c.text for c in await chunks_of(node_id)] == ["Now just one line."]
    assert await chunks_of(node_id, "summary") == []
    assert [c.text for c in await chunks_of(node_id, "research_form")] == ["Kept?"]
    assert "summary" not in (await node_of(node_id)).metadata_


async def test_a_link_is_chunked_from_its_page_and_your_note() -> None:
    node_id = await make_node("Worth reading for the erosion part.", type="source",
                              source_url="https://example.org/ion")  # fmt: skip
    async with get_sessionmaker()() as session, session.begin():
        session.add(
            Extract(
                node_id=node_id,
                format="markdown",
                text="# Ion drives\n\nGrids erode.",
                content_sha256="x",
                char_count=24,
            )
        )

    await run("chunk_node", node_id)

    [only] = await chunks_of(node_id)
    assert only.text == (
        "# Ion drives\n\nGrids erode.\n\n## Your note\n\nWorth reading for the erosion part."
    )


async def test_nothing_to_chunk_and_deleted_nodes() -> None:
    empty = await make_node(None, type="topic")
    gone = await make_node("x")
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(
            update(Node).where(Node.id == gone).values(deleted_at=Node.updated_at)
        )

    assert (await run("chunk_node", empty)).output == {"chunks": 0, "tokens": 0}
    assert (await run("chunk_node", gone)).output == {"skipped": "deleted"}
    assert await queued() == []


# ---------------------------------------------------------------- summarise_node


async def chunked(body: str | None = None, **fields: Any) -> uuid.UUID:
    node_id = await make_node(body or long_body(), **fields)
    await run("chunk_node", node_id)
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(update(Job).values(status="done"))  # only what each test runs
    return node_id


async def test_map_reduce_writes_chunk_summaries_and_one_document_summary(
    ollama: FakeOllama,
) -> None:
    node_id = await chunked()
    count = len(await chunks_of(node_id))

    job = await run("summarise_node", node_id)

    assert job.status == "done", job.error
    assert all(c.summary == "This part, briefly." for c in await chunks_of(node_id))
    [summary] = await chunks_of(node_id, "summary")
    assert summary.text == "The whole document, briefly."
    assert (await node_of(node_id)).metadata_["summary"] == "The whole document, briefly."
    assert len(ollama.chats) == count + 1  # one per chunk, then one reduce
    recorded = (job.prompt_name, job.prompt_version, job.model)
    assert recorded == ("summary_reduce", "v1", "test-model")
    assert await queued() == ["embed_node"]


async def test_the_map_prompt_names_the_document_and_the_section(ollama: FakeOllama) -> None:
    node_id = await chunked()

    await run("summarise_node", node_id)

    first = ollama.chats[0]["messages"][1]["content"]
    assert "Document: Ion drives" in first and "Section: Ion drives" in first
    assert "Sentence 0 explains" in first


async def test_summarising_resumes_where_it_stopped(ollama: FakeOllama) -> None:
    node_id = await chunked()
    chunks = await chunks_of(node_id)
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(
            update(Chunk).where(Chunk.id == chunks[0].id).values(summary="Done before.")
        )

    await run("summarise_node", node_id)

    assert len(ollama.chats) == len(chunks)  # the rest, then the reduce
    assert (await chunks_of(node_id))[0].summary == "Done before."


async def test_one_bad_chunk_summary_is_retried_at_once_with_the_error(
    ollama: FakeOllama,
) -> None:
    node_id = await chunked()
    too_long = "One. Two. Three. Four."
    ollama.answers = [json.dumps({"summary": too_long}), json.dumps({"summary": "Fixed."})]

    job = await run("summarise_node", node_id)

    assert (job.status, job.attempts) == ("done", 1)
    assert (await chunks_of(node_id))[0].summary == "Fixed."
    retry = ollama.chats[1]["messages"][1]["content"]
    assert "Your previous answer couldn't be used" in retry and "at most 3 sentences" in retry


async def test_very_long_documents_reduce_in_rounds(
    ollama: FakeOllama, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(summarise_module, "REDUCE_GROUP_TOKENS", 20)
    node_id = await chunked()
    count = len(await chunks_of(node_id))

    await run("summarise_node", node_id)

    reduces = [c for c in ollama.chats if "Summaries of its parts" in c["messages"][1]["content"]]
    assert len(ollama.chats) == count + len(reduces) and len(reduces) > 1
    assert (await node_of(node_id)).metadata_["summary"] == "The whole document, briefly."


async def test_short_documents_arent_summarised(ollama: FakeOllama) -> None:
    node_id = await chunked("Just a line.")

    job = await run("summarise_node", node_id)

    assert job.output == {"skipped": "short"} and ollama.chats == []


# ---------------------------------------------------------------- embed_node


async def test_every_chunk_is_embedded_with_the_document_prefix(ollama: FakeOllama) -> None:
    node_id = await chunked()
    async with get_sessionmaker()() as session, session.begin():
        session.add(Chunk(node_id=node_id, kind="summary", seq=0, text="The gist."))
    count = len(await chunks_of(node_id)) + 1

    job = await run("embed_node", node_id)

    assert job.output == {"embedded": count, "model": "nomic-embed-text"}
    assert job.model == "nomic-embed-text"
    every = await chunks_of(node_id) + await chunks_of(node_id, "summary")
    assert all(c.embedding is not None and c.embedding_model == "nomic-embed-text" for c in every)
    inputs = [text for batch in ollama.embeds for text in batch]
    assert len(inputs) == count and all(len(b) <= 16 for b in ollama.embeds)
    assert all(text.startswith("search_document: Ion drives\n\n") for text in inputs)


async def test_embedding_again_does_nothing(ollama: FakeOllama) -> None:
    node_id = await chunked("One line.")
    await run("embed_node", node_id)

    job = await run("embed_node", node_id)

    assert job.output == {"embedded": 0, "model": "nomic-embed-text"}
    assert len(ollama.embeds) == 1


async def test_chunks_from_another_embedding_model_are_redone(ollama: FakeOllama) -> None:
    node_id = await chunked("One line.")
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(
            update(Chunk)
            .where(Chunk.node_id == node_id)
            .values(embedding=[0.0] * EMBED_DIM, embedding_model="old-model")
        )

    job = await run("embed_node", node_id)

    assert job.output == {"embedded": 1, "model": "nomic-embed-text"}


async def test_the_sweep_queues_nodes_with_unembedded_chunks() -> None:
    waiting = await chunked("One line.")
    busy = await chunked("Another line.")
    async with get_sessionmaker()() as session, session.begin():
        await queue.enqueue(
            session,
            queue.JobSpec("embed_node", {"node_id": str(busy)}, dedupe_key=f"embed_node:{busy}"),
        )

    async with get_sessionmaker()() as session, session.begin():
        assert await queue.sweep_unembedded(session) == 1
    async with get_sessionmaker()() as session:
        inputs = [
            j.input["node_id"]
            for j in await session.scalars(select(Job).where(Job.status == "queued"))
        ]
    assert sorted(inputs) == sorted([str(waiting), str(busy)])
