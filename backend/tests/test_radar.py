"""The research radar (P2-13, D-079). arXiv and Semantic Scholar are a mock transport;
Ollama is the pipeline's fake (embeddings and the judge)."""

import hashlib
import json
import math
import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.db import get_sessionmaker
from app.ingest import fetch, links
from app.models import Chunk, Edge, Job, LinkSuggestion, Node, RadarQuery
from app.models.ingest import EMBED_DIM
from app.radar import sources
from app.services import radar, suggestions
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from tests.factories import syncable
from tests.test_pipeline import FakeOllama, ollama, run  # noqa: F401 (fixture)

MODEL = "nomic-embed-text"


def atom(*papers: tuple[str, str, str]) -> str:
    """An arXiv answer: (id, title, abstract) per paper."""
    entries = "".join(
        f"""<entry><id>http://arxiv.org/abs/{pid}v2</id><title>{title}</title>
        <summary>{abstract}</summary><published>2026-10-20T00:00:00Z</published>
        <author><name>Ada Lovelace</name></author><author><name>Carl Sagan</name></author>
        </entry>"""
        for pid, title, abstract in papers
    )
    return f'<feed xmlns="http://www.w3.org/2005/Atom">{entries}</feed>'


def s2(*papers: dict[str, Any]) -> dict[str, Any]:
    return {"total": len(papers), "data": list(papers)}


class Web:
    def __init__(self) -> None:
        self.arxiv: list[str] = [atom()]
        self.s2: list[httpx.Response] = []
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.host == "export.arxiv.org":
            body = self.arxiv.pop(0) if len(self.arxiv) > 1 else self.arxiv[0]
            return httpx.Response(200, text=body, headers={"content-type": "application/atom+xml"})
        if request.url.host == "api.semanticscholar.org":
            return self.s2.pop(0) if self.s2 else httpx.Response(200, json=s2())
        return httpx.Response(404)


@pytest.fixture
def web(monkeypatch: pytest.MonkeyPatch) -> Iterator[Web]:
    async def public(url: str) -> None:
        return None

    monkeypatch.setattr(fetch, "check_public", public)
    monkeypatch.setattr(links, "ARXIV_GAP_SECONDS", 0.0)
    monkeypatch.setattr(sources, "S2_GAP_WITHOUT_KEY", 0.0)
    fake = Web()
    fetch.use_transport(httpx.MockTransport(fake))
    yield fake
    fetch.use_transport(None)


def vector(degrees: float) -> list[float]:
    rad = math.radians(degrees)
    return [math.cos(rad), math.sin(rad)] + [0.0] * (EMBED_DIM - 2)


def similar(similarity: float) -> list[float]:
    return vector(math.degrees(math.acos(similarity)))


FORM = {
    "core_question": "Can a cubesat fly a krypton Hall thruster?",
    "terms": ["Hall thruster", "krypton"],
    "subfields": ["electric propulsion"],
    "queries": ["krypton Hall thruster cubesat"],
    "written_by": "spark",
}


async def make_idea(*, embedded: bool = True, **fields: Any) -> uuid.UUID:
    """An idea with a research form, its chunk embedded at angle 0, and one query."""
    values = {
        "type": "idea",
        "title": "Hall thruster cubesat",
        "body": "Could a cubesat fly a tiny Hall thruster on krypton?",
        "metadata_": {"research_form": FORM},
    } | fields
    node = Node(**syncable(**values))
    async with get_sessionmaker()() as session, session.begin():
        session.add(node)
        await session.flush()
        session.add(
            Chunk(
                node_id=node.id,
                kind="research_form",
                seq=0,
                text="Can a cubesat fly a krypton Hall thruster?",
                embedding=vector(0) if embedded else None,
                embedding_model=MODEL if embedded else None,
            )
        )
        session.add(RadarQuery(idea_node_id=node.id, query=FORM["queries"][0]))
    return node.id


async def paper_nodes() -> list[Node]:
    async with get_sessionmaker()() as session:
        return list(
            await session.scalars(select(Node).where(Node.type == "source").order_by(Node.title))
        )


async def set_paper_vector(node_id: uuid.UUID, at: list[float]) -> None:
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(
            update(Chunk)
            .where(Chunk.node_id == node_id, Chunk.kind == "content")
            .values(embedding=at, embedding_model=MODEL)
        )


def judge(*items: tuple[bool, str, str]) -> str:
    return json.dumps(
        {
            "verdicts": [
                {"n": i, "reason": reason, "related": related, "strength": strength}
                for i, (related, strength, reason) in enumerate(items, start=1)
            ]
        }
    )


# ---------------------------------------------------------------- the sources


def test_arxiv_query_ors_the_words_and_limits_the_dates() -> None:
    query = sources.arxiv_search_query(
        "Krypton vs xenon for a Hall thruster", date(2026, 9, 26), date(2026, 10, 26)
    )
    assert query == (
        "(all:krypton OR all:xenon OR all:hall OR all:thruster)"
        " AND submittedDate:[202609260000 TO 202610262359]"
    )


def test_arxiv_and_semantic_scholar_answers_become_papers() -> None:
    [paper] = sources.parse_arxiv(
        atom(("2410.01234", " Krypton  Hall\nthrusters ", "We fly one.")).encode()
    )
    assert (paper.arxiv_id, paper.title, paper.year) == (
        "2410.01234",
        "Krypton Hall thrusters",
        2026,
    )
    assert paper.url == "https://arxiv.org/abs/2410.01234" and paper.authors == [
        "Ada Lovelace",
        "Carl Sagan",
    ]

    body = json.dumps(
        s2(
            {
                "paperId": "abc",
                "title": "Plasma",
                "abstract": "A study.",
                "year": 2026,
                "externalIds": {"DOI": "10.1/X", "ArXiv": "2410.09999"},
                "authors": [{"name": "Lise Meitner"}],
                "publicationDate": "2026-10-01",
            },
            {"paperId": "def", "title": "No abstract", "abstract": None},
        )
    ).encode()
    [found] = sources.parse_semantic_scholar(body)
    assert (found.s2_id, found.doi, found.arxiv_id) == ("abc", "10.1/X", "2410.09999")
    assert found.url == "https://arxiv.org/abs/2410.09999"


def test_the_first_run_looks_back_thirty_days() -> None:
    now = datetime(2026, 10, 26, 3, 5, tzinfo=UTC)
    assert sources.since_date(None, now, 30) == date(2026, 9, 26)
    assert sources.since_date(now - timedelta(days=1), now, 30) == date(2026, 10, 25)


# ---------------------------------------------------------------- fetching


async def test_a_run_stores_new_papers_once_and_queues_matching(
    web: Web,
    ollama: FakeOllama,  # noqa: F811
) -> None:
    idea = await make_idea()
    web.arxiv = [atom(("2410.01234", "Krypton Hall thrusters", "We fly one on a cubesat."))]
    web.s2 = [
        httpx.Response(
            200,
            json=s2(
                {
                    "paperId": "s2-1",
                    "title": "Krypton Hall thrusters (again)",
                    "abstract": "Same paper.",
                    "externalIds": {"ArXiv": "2410.01234"},
                },
                {
                    "paperId": "s2-2",
                    "title": "Small thruster erosion",
                    "abstract": "Walls erode.",
                    "externalIds": {"DOI": "10.5/ERO"},
                    "year": 2026,
                },
            ),
        )
    ]

    job = await run("radar_fetch", idea)

    assert job.status == "done", job.error
    assert job.output is not None and job.output["papers_new"] == 2
    papers = await paper_nodes()
    assert [p.title for p in papers] == ["Krypton Hall thrusters", "Small thruster erosion"]
    first = papers[0]
    assert first.status == "suggested" and first.id == radar.paper_node_id(
        sources.Paper("arxiv", "", "", arxiv_id="2410.01234")
    )
    assert first.metadata_["radar"]["ideas"] == [str(idea)]
    assert (
        first.metadata_["abstract"] == "We fly one on a cubesat."
        and first.metadata_["processed"] is True
    )
    async with get_sessionmaker()() as session:
        query = await session.scalar(select(RadarQuery))
        kinds = (await session.scalars(select(Job.kind).where(Job.status == "queued"))).all()
    assert query is not None and query.last_run_at is not None
    assert sorted(kinds) == ["embed_node", "embed_node", "radar_match"]
    arxiv_request = next(r for r in web.requests if r.url.host == "export.arxiv.org")
    assert "submittedDate" in parse_qs(urlsplit(str(arxiv_request.url)).query)["search_query"][0]
    assert "Spark/" in arxiv_request.headers["user-agent"]

    # The same paper found again (or for another idea) makes no second node.
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(update(Job).values(status="done"))
    again = await run("radar_fetch", idea)
    assert again.output is not None and again.output["papers_new"] == 0
    assert len(await paper_nodes()) == 2


async def test_a_paper_you_saved_yourself_isnt_suggested(web: Web, ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea()
    mine = Node(
        **syncable(
            type="source",
            title="Mine",
            source_url="https://arxiv.org/abs/2410.01234",
            metadata_={"kind": "paper", "arxiv_id": "2410.01234"},
        )
    )
    async with get_sessionmaker()() as session, session.begin():
        session.add(mine)
    web.arxiv = [atom(("2410.01234", "Krypton Hall thrusters", "We fly one."))]

    await run("radar_fetch", idea)

    assert [p.title for p in await paper_nodes()] == ["Mine"]


async def test_semantic_scholar_saying_slow_down_is_left_out_for_the_run(
    web: Web,
    ollama: FakeOllama,  # noqa: F811
) -> None:
    first = await make_idea()
    await make_idea(title="Second idea")
    web.s2 = [httpx.Response(429)]

    job = await run("radar_fetch", first)

    assert job.status == "done"
    assert job.output is not None and job.output["semantic_scholar"] == "rate_limited"
    assert len([r for r in web.requests if r.url.host == "api.semanticscholar.org"]) == 1
    assert len([r for r in web.requests if r.url.host == "export.arxiv.org"]) == 2
    async with get_sessionmaker()() as session:
        state = await radar.read_state(session)
    assert state["semantic_scholar"] == "rate_limited" and state["last_run_at"]


async def test_arxiv_unreachable_for_every_query_retries_later(
    web: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    idea = await make_idea()

    async def down(*args: Any, **kwargs: Any) -> list[sources.Paper]:
        raise fetch.Unreachable("The site took too long to answer.")

    monkeypatch.setattr(sources, "search_arxiv", down)
    job = await run("radar_fetch", idea)

    assert job.status == "queued" and "arXiv couldn't be reached" in (job.error or "")
    async with get_sessionmaker()() as session:
        query = await session.scalar(select(RadarQuery))
    assert query is not None and query.last_run_at is None  # next time, from the same date


async def test_embedding_a_radar_paper_queues_no_link_suggestions(
    web: Web,
    ollama: FakeOllama,  # noqa: F811
) -> None:
    idea = await make_idea()
    web.arxiv = [atom(("2410.01234", "Krypton Hall thrusters", "We fly one on a cubesat."))]
    await run("radar_fetch", idea)
    [paper] = await paper_nodes()

    await run("embed_node", paper.id)

    async with get_sessionmaker()() as session:
        kinds = (await session.scalars(select(Job.kind).where(Job.status == "queued"))).all()
    assert "link_suggest" not in kinds


# ---------------------------------------------------------------- matching


async def stored_paper(title: str, at: list[float], idea: uuid.UUID) -> uuid.UUID:
    arxiv_id = f"2410.{int(hashlib.sha256(title.encode()).hexdigest(), 16) % 99999:05d}"
    paper = sources.Paper(
        "arxiv",
        title,
        f"{title}: an abstract.",
        arxiv_id=arxiv_id,
        url=f"https://arxiv.org/abs/{arxiv_id}",
    )
    async with get_sessionmaker()() as session, session.begin():
        query = await session.scalar(select(RadarQuery).where(RadarQuery.idea_node_id == idea))
        assert query is not None
        await radar.store_papers(session, [paper], query, datetime.now(UTC))
    node_id = radar.paper_node_id(paper)
    await set_paper_vector(node_id, at)
    return node_id


async def test_the_best_related_paper_becomes_the_nights_one_match(ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea()
    close = await stored_paper("Krypton Hall thrusters at 20 W", similar(0.85), idea)
    also = await stored_paper("Hall thruster wall erosion", similar(0.8), idea)
    await stored_paper("Unrelated plasma", similar(0.4), idea)  # below MIN_SIMILARITY
    ollama.answers.append(
        judge(
            (True, "strong", "Flies krypton Hall thrusters at the 20 W your cubesat idea has."),
            (True, "some", "Measures the wall erosion your idea worries about."),
        )
    )

    job = await run("radar_match", idea)

    assert job.status == "done", job.error
    assert (job.prompt_name, job.prompt_version) == ("radar_judge", "v1")
    assert job.output is not None and (job.output["candidates"], job.output["matches"]) == (2, 1)
    async with get_sessionmaker()() as session:
        [edge] = (await session.scalars(select(Edge))).all()
        rows = (await session.scalars(select(LinkSuggestion))).all()
        paper = await session.get(Node, close)
    assert (edge.src, edge.dst, edge.status, edge.type) == (close, idea, "suggested", "relates_to")
    assert edge.reason == "Flies krypton Hall thrusters at the 20 W your cubesat idea has."
    assert edge.expires_at is not None
    assert {r.candidate_id for r in rows} == {close, also}  # both judged, once
    assert all(r.pair_type == "idea-source" and r.prompt_name == "radar_judge" for r in rows)
    assert paper is not None and "matched_at" in paper.metadata_["radar"]
    prompt = ollama.chats[0]["messages"][1]["content"]
    assert "Core question: Can a cubesat fly a krypton Hall thruster?" in prompt
    assert "1. Krypton Hall thrusters at 20 W" in prompt

    # Judged once: the next night there's nothing to ask the model about.
    again = await run("radar_match", idea)
    assert again.output == {"candidates": 0, "matches": 0} and len(ollama.chats) == 1


async def test_no_match_when_the_judge_says_no(ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea()
    await stored_paper("Plasma in general", similar(0.7), idea)
    ollama.answers.append(judge((False, "weak", "Only about plasma in general.")))

    job = await run("radar_match", idea)

    assert job.output is not None and job.output["matches"] == 0
    async with get_sessionmaker()() as session:
        assert (await session.scalars(select(Edge))).all() == []


async def test_an_idea_without_an_embedded_form_waits(ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea(embedded=False)
    await stored_paper("Krypton Hall thrusters", similar(0.9), idea)

    job = await run("radar_match", idea)

    assert job.output == {"candidates": 0, "matches": 0} and ollama.chats == []


# ---------------------------------------------------------------- schedule and API


async def test_the_nightly_run_is_queued_once_per_night() -> None:
    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {"radar_fetch": HANDLERS["radar_fetch"]})
    assert not await worker.radar_if_due()  # no idea has queries yet
    await make_idea()
    assert await worker.radar_if_due()
    assert not await worker.radar_if_due()  # asked for already tonight
    await worker.close()
    async with get_sessionmaker()() as session:
        jobs = (await session.scalars(select(Job).where(Job.kind == "radar_fetch"))).all()
    assert [j.input for j in jobs] == [{"trigger": "nightly"}]


async def test_run_now_status_and_matches(auth_client: AsyncClient, ollama: FakeOllama) -> None:  # noqa: F811
    idea = await make_idea()
    paper = await stored_paper("Krypton Hall thrusters at 20 W", similar(0.85), idea)
    ollama.answers.append(judge((True, "strong", "Flies krypton at 20 W.")))
    await run("radar_match", idea)

    started = await auth_client.post("/api/radar/run")
    again = await auth_client.post("/api/radar/run")

    assert started.status_code == 202 and started.json()["running"] is True
    assert again.status_code == 202
    async with get_sessionmaker()() as session:
        assert len((await session.scalars(select(Job).where(Job.kind == "radar_fetch"))).all()) == 1

    [match] = (await auth_client.get("/api/radar/matches")).json()
    assert match | {"found_at": None} == {
        "id": str(suggestions.suggestion_edge_id(paper, idea, "relates_to")),
        "paper_id": str(paper),
        "title": "Krypton Hall thrusters at 20 W",
        "authors": [],
        "year": None,
        "source": "arxiv",
        "url": match["url"],
        "pdf_url": match["pdf_url"],
        "idea_id": str(idea),
        "idea_title": "Hall thruster cubesat",
        "reason": "Flies krypton at 20 W.",
        "found_at": None,
        "status": "new",
    }
    assert match["url"].startswith("https://arxiv.org/abs/")

    assert (await auth_client.post(f"/api/edges/{match['id']}/dismiss")).status_code == 200
    assert (await auth_client.get("/api/radar/matches", params={"status": "new"})).json() == []
    [gone] = (await auth_client.get("/api/radar/matches", params={"status": "dismissed"})).json()
    assert gone["paper_id"] == str(paper)

    status = (await auth_client.get("/api/radar/status")).json()
    assert status["has_queries"] is True and status["last_run_at"] is None


async def test_radar_needs_sign_in(client: AsyncClient) -> None:
    assert (await client.get("/api/radar/status")).status_code == 401
    assert (await client.post("/api/radar/run")).status_code == 401
