"""Hybrid search and chat with notes (P2-10, D-076). Ollama is a fake: embeddings are fixed
vectors, chat answers stream as server-sent events like the OpenAI API's."""

import json
import uuid
from collections.abc import Iterator
from typing import Any

import httpx2
import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.config import get_settings
from app.db import get_sessionmaker
from app.llm import client
from app.models import Chunk, Job, Node
from app.models.ingest import EMBED_DIM
from app.services import jobs as queue
from app.services.search import fuse, hybrid
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from app.worker.tasks import chat_notes as chat_module
from app.worker.tasks import summarise_node as summarise_module
from app.worker.tasks.chat_notes import NOT_IN_NOTES, ChatAnswer, cited_numbers, where
from tests.factories import syncable

MODEL = "nomic-embed-text"


def axis(i: int) -> list[float]:
    """A unit vector along one axis: cosine distance 0 to itself, 1 to the others."""
    return [1.0 if d == i else 0.0 for d in range(EMBED_DIM)]


def near(i: int, j: int, weight: float = 0.8) -> list[float]:
    vector = [0.0] * EMBED_DIM
    vector[i], vector[j] = weight, (1 - weight**2) ** 0.5
    return vector


class FakeOllama:
    """Embeddings: `query_vector` for every input. Chat: streams `answers` (else '[1]')."""

    def __init__(self) -> None:
        self.query_vector = axis(0)
        self.answers: list[str] = []
        self.chats: list[dict[str, Any]] = []
        self.embeds: list[list[str]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if request.url.path.endswith("/embeddings"):
            self.embeds.append(body["input"])
            data = [
                {"object": "embedding", "index": i, "embedding": self.query_vector}
                for i in range(len(body["input"]))
            ]
            return httpx2.Response(
                200, json={"object": "list", "model": body["model"], "data": data}
            )
        self.chats.append(body)
        answer = self.answers.pop(0) if self.answers else "Ion thrusters are efficient [1]."
        pieces = [answer[i : i + 7] for i in range(0, len(answer), 7)]
        events = "".join(
            "data: "
            + json.dumps(
                {
                    "id": "x",
                    "object": "chat.completion.chunk",
                    "created": 0,
                    "model": body["model"],
                    "choices": [{"index": 0, "delta": {"content": p}, "finish_reason": None}],
                }
            )
            + "\n\n"
            for p in pieces
        )
        return httpx2.Response(
            200,
            content=(events + "data: [DONE]\n\n").encode(),
            headers={"content-type": "text/event-stream"},
        )


@pytest.fixture
def ollama(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeOllama]:
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("EMBED_MODEL", MODEL)
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
    get_settings.cache_clear()
    fake = FakeOllama()
    client.use_transport(httpx2.MockTransport(fake))
    yield fake
    client.use_transport(None)
    monkeypatch.undo()
    get_settings.cache_clear()


async def note(
    title: str,
    *chunks: tuple[str, list[float] | None],
    model: str = MODEL,
    locators: list[dict[str, Any] | None] | None = None,
    **fields: Any,
) -> uuid.UUID:
    """A node with content chunks, each with its text and embedding."""
    node = Node(**syncable(type="note", title=title, metadata_={}, **fields))
    async with get_sessionmaker()() as session, session.begin():
        session.add(node)
        await session.flush()
        for seq, (text, vector) in enumerate(chunks):
            session.add(
                Chunk(
                    node_id=node.id,
                    kind="content",
                    seq=seq,
                    text=text,
                    locator=(locators or [None] * len(chunks))[seq],
                    token_count=len(text) // 4,
                    embedding=vector,
                    embedding_model=model if vector else None,
                )
            )
    return node.id


async def run(*kinds: str) -> None:
    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {k: HANDLERS[k] for k in kinds})
    while await worker.run_once():
        pass
    await worker.close()


async def job(job_id: str | uuid.UUID) -> Job:
    async with get_sessionmaker()() as session:
        found = await session.get(Job, uuid.UUID(str(job_id)))
        assert found is not None
        return found


# ---------------------------------------------------------------- ranking


def test_rrf_rewards_agreement_and_rank() -> None:
    a, b, c, d = (uuid.uuid4() for _ in range(4))

    scores = fuse([a, b, c], [b, d])

    assert scores[b] == pytest.approx(1 / 62 + 1 / 61)  # 2nd in one list, 1st in the other
    assert sorted(scores, key=lambda k: -scores[k]) == [b, a, d, c]
    assert fuse() == {}


async def test_hybrid_merges_full_text_and_vectors() -> None:
    words = await note("Ion drives", ("Gridded ion thrusters erode slowly.", axis(5)))
    meaning = await note("Electric propulsion", ("Electric engines sip propellant.", axis(0)))
    both = await note("Hall thrusters", ("Hall thrusters are ion thrusters too.", near(0, 7)))
    await note("Gardening", ("Tomatoes like sun.", axis(9)))

    async with get_sessionmaker()() as session:
        hits = await hybrid(session, "ion thrusters", axis(0), MODEL, limit=3)

    assert hits[0].node_id == both  # in both lists
    assert {h.node_id for h in hits} == {words, meaning, both}
    assert hits[0].text_rank is not None and hits[0].vector_rank is not None


async def test_hybrid_keeps_two_chunks_per_note_and_only_visible_notes() -> None:
    long = await note(
        "A long PDF",
        *[(f"Solar sails part {i} about sails.", axis(0)) for i in range(5)],
        locators=[{"page": i + 1} for i in range(5)],
    )
    other = await note("Short", ("Sails catch light.", axis(0)))
    await note("Gone", ("Sails sails sails.", axis(0)), deleted_at=syncable()["created_at"])
    await note("Put away", ("Sails sails.", axis(0)), status="archived")
    await note("Radar paper", ("Sails paper.", axis(0)), status="suggested")
    old = await note("Old model", ("Sails, old.", axis(0)), model="another-embedder")

    async with get_sessionmaker()() as session:
        hits = await hybrid(session, "sails", axis(0), MODEL, limit=10)

    found = sorted(str(h.node_id) for h in hits)
    assert found == sorted([str(long), str(long), str(other), str(old)])
    # Another model's vector isn't comparable: that note is found by its words only.
    (stale,) = [h for h in hits if h.node_id == old]
    assert stale.text_rank is not None and stale.vector_rank is None


async def test_without_a_vector_its_full_text_alone() -> None:
    await note("Ion drives", ("Gridded ion thrusters erode slowly.", None))

    async with get_sessionmaker()() as session:
        hits = await hybrid(session, "erode", None, None)

    assert [h.title for h in hits] == ["Ion drives"]
    assert hits[0].vector_rank is None


# ---------------------------------------------------------------- citations


def test_citations_are_read_from_the_answer() -> None:
    assert cited_numbers("A [1]. B [2, 4]. C [3-5]. D [1].") == [1, 2, 3, 4, 5]
    assert cited_numbers("No citations here (2024).") == []
    assert where({"page": 4}) == "p. 4"
    assert where({"pages": [4, 6]}) == "pp. 4–6"
    assert where({"heading_path": ["Methods", "Grids"]}) == "Methods › Grids"
    assert where(None) == ""


@pytest.mark.parametrize(
    ("answer", "ok"),
    [
        ("Grids erode [1] and wear [2].", True),
        ("Your notes don't say. They cover sails [1].", True),
        ("Your notes don’t say.", True),
        ("Grids erode.", False),  # no citation
        ("Grids erode [3].", False),  # only two passages
    ],
)
def test_an_answer_must_cite_real_passages_or_say_the_notes_dont(answer: str, ok: bool) -> None:
    if ok:
        assert ChatAnswer(answer=answer, passages=2).answer == answer
    else:
        with pytest.raises(ValueError):
            ChatAnswer(answer=answer, passages=2)


# ---------------------------------------------------------------- the jobs, through the API


async def test_search_is_a_job_the_app_polls(auth_client: AsyncClient, ollama: FakeOllama) -> None:
    ion = await note("Ion drives", ("Gridded ion thrusters erode slowly.", axis(0)))

    started = await auth_client.post("/api/search", json={"q": "ion erosion"})
    again = await auth_client.post("/api/search", json={"q": "ion erosion"})
    assert started.status_code == 202
    assert started.json()["status"] == "queued"
    assert again.json()["job_id"] == started.json()["job_id"]  # the same search, still waiting
    assert (await job(started.json()["job_id"])).priority == 10

    await run("search")
    result = (await auth_client.get(f"/api/search/{started.json()['job_id']}")).json()

    assert result["status"] == "done" and result["vector"] is True
    assert [r["node_id"] for r in result["results"]] == [str(ion)]
    assert result["results"][0]["snippet"] == "Gridded ion thrusters erode slowly."
    assert ollama.embeds == [["search_query: ion erosion"]]


async def test_chat_streams_then_keeps_a_validated_answer_with_citations(
    auth_client: AsyncClient, ollama: FakeOllama, monkeypatch: pytest.MonkeyPatch
) -> None:
    ion = await note(
        "Ion drives",
        ("Gridded ion thrusters erode slowly.", axis(0)),
        locators=[{"page": 4}],
    )
    ollama.answers = ["Their grids erode slowly over years [1]."]
    monkeypatch.setattr(chat_module, "SAVE_EVERY_SECONDS", 0.0)
    partials: list[str] = []
    report = queue.report

    async def spy(session: Any, job_id: uuid.UUID, attempts: int, output: dict[str, Any]) -> bool:
        partials.append(output["answer"])
        return await report(session, job_id, attempts, output)

    monkeypatch.setattr(queue, "report", spy)

    started = await auth_client.post(
        "/api/chat/notes", json={"question": "Why do ion drives wear?"}
    )
    await run("chat_notes")
    answer = (await auth_client.get(f"/api/chat/notes/{started.json()['job_id']}")).json()

    assert answer["status"] == "done" and answer["partial"] is False
    assert answer["answer"] == "Their grids erode slowly over years [1]."
    assert answer["grounded"] is True
    assert [(c["n"], c["node_id"], c["where"]) for c in answer["citations"]] == [
        (1, str(ion), "p. 4")
    ]
    assert len(partials) > 2 and partials == sorted(partials, key=len)  # it grew
    prompt = ollama.chats[0]["messages"][1]["content"]
    assert "[1] Ion drives (p. 4)" in prompt and "Why do ion drives wear?" in prompt
    finished = await job(started.json()["job_id"])
    assert (finished.prompt_name, finished.prompt_version) == ("chat_notes", "v1")


async def test_an_answer_citing_a_passage_that_doesnt_exist_is_retried_and_never_kept(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    await note("Ion drives", ("Gridded ion thrusters erode slowly.", axis(0)))
    ollama.answers = ["Grids erode [7].", "Grids erode [1]."]

    started = await auth_client.post("/api/chat/notes", json={"question": "Why?"})

    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {"chat_notes": HANDLERS["chat_notes"]})
    await worker.run_once()
    first = await job(started.json()["job_id"])
    assert first.status == "queued" and "[7] doesn't exist" in (first.error or "")
    assert (first.output or {}).get("answer") == ""  # the bad answer isn't kept
    await worker.run_once()
    await worker.close()

    assert (await job(started.json()["job_id"])).output["answer"] == "Grids erode [1]."  # type: ignore[index]
    assert "[7] doesn't exist" in ollama.chats[1]["messages"][1]["content"]  # told what to fix


async def test_with_nothing_relevant_it_says_so_without_asking_the_model(
    auth_client: AsyncClient, ollama: FakeOllama
) -> None:
    started = await auth_client.post("/api/chat/notes", json={"question": "Anything?"})
    await run("chat_notes")
    answer = (await auth_client.get(f"/api/chat/notes/{started.json()['job_id']}")).json()

    assert (answer["answer"], answer["grounded"], answer["citations"]) == (NOT_IN_NOTES, False, [])
    assert ollama.chats == []


async def test_reading_another_kind_of_job_is_not_found(auth_client: AsyncClient) -> None:
    started = await auth_client.post("/api/search", json={"q": "sails"})

    response = await auth_client.get(f"/api/chat/notes/{started.json()['job_id']}")

    assert response.status_code == 404


# ---------------------------------------------------------------- a waiting question goes first


async def test_a_running_summary_makes_way_for_a_waiting_question(
    ollama: FakeOllama, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.test_pipeline import FakeOllama as SummaryOllama

    client.use_transport(httpx2.MockTransport(SummaryOllama()))
    node_id = await note(
        "Book",
        *[(f"Part {i}. " + "Thrusters trade thrust for efficiency. " * 60, None) for i in range(3)],
    )
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(update(Node).where(Node.id == node_id).values(metadata_={}))
        await queue.enqueue(session, queue.JobSpec("summarise_node", {"node_id": str(node_id)}))
        await queue.enqueue(
            session,
            queue.JobSpec("search", {"q": "thrust"}, 10, "test-search"),
        )
        # The search came in after the summary started: hold it back until then.
        await session.execute(update(Job).where(Job.kind == "search").values(status="parked"))
    monkeypatch.setattr(summarise_module, "SLICE_SECONDS", 3600.0)

    async def up() -> bool:
        return True

    async def search_arrives(_: uuid.UUID, reading: dict[str, int] | None) -> None:
        async with get_sessionmaker()() as session, session.begin():
            await session.execute(update(Job).where(Job.kind == "search").values(status="queued"))

    monkeypatch.setattr(summarise_module, "_set_reading", search_arrives)
    monkeypatch.setattr(summarise_module, "pdf_pages", lambda node: 3)
    for chunk in await _chunks(node_id):
        async with get_sessionmaker()() as session, session.begin():
            await session.execute(
                update(Chunk).where(Chunk.id == chunk).values(locator={"page": 1})
            )
    worker = Worker(get_sessionmaker(), up, {"summarise_node": HANDLERS["summarise_node"]})
    await worker.run_once()
    await worker.close()

    summary = await _summary_job()
    assert (summary.status, summary.attempts) == ("queued", 0)  # made way after one part
    done = [c for c in await _chunk_rows(node_id) if c.summary]
    assert len(done) == 1


async def _chunks(node_id: uuid.UUID) -> list[uuid.UUID]:
    async with get_sessionmaker()() as session:
        return list(await session.scalars(select(Chunk.id).where(Chunk.node_id == node_id)))


async def _chunk_rows(node_id: uuid.UUID) -> list[Chunk]:
    async with get_sessionmaker()() as session:
        return list(await session.scalars(select(Chunk).where(Chunk.node_id == node_id)))


async def _summary_job() -> Job:
    async with get_sessionmaker()() as session:
        found = await session.scalar(select(Job).where(Job.kind == "summarise_node"))
        assert found is not None
        return found


def test_a_long_passage_is_cut_around_what_the_question_asks() -> None:
    from app.worker.tasks.chat_notes import focus

    filler = " ".join(f"Sentence {i} is about something else entirely." for i in range(60))
    key = "The big Transformer reached 28.4 BLEU on English-to-German translation."
    text = f"{filler} {key} {filler}"

    window = focus(text, "What BLEU score did the Transformer reach on English-to-German?", 400)

    assert key in window
    assert window.startswith("… ") and window.endswith(" …")
    assert len(window) <= 400 + 4
    assert focus("Short enough.", "anything", 400) == "Short enough."
