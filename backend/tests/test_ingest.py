"""Ingestion: reading links and text (P2-07, D-073). The network is a mock transport."""

import uuid
from collections.abc import Callable, Iterator
from typing import Any

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.db import get_sessionmaker
from app.ingest import fetch, links
from app.models import Extract, Job, Node
from app.services import jobs as queue
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from app.worker.tasks import ingest_node as ingest_module
from tests.api import new_id

PUBLIC = "93.184.215.14"  # a public address: no DNS needed in tests

ARTICLE = f"""<html><head><title>Ion drives explained</title>
<meta property="og:site_name" content="Space Notes">
<meta name="author" content="A. Writer">
<meta property="article:published_time" content="2024-05-02">
</head><body><article><h1>Ion drives explained</h1>
<p>{"Ion thrusters trade thrust for efficiency. " * 30}</p>
<h2>Erosion</h2><p>{"Grids erode over years of firing. " * 20}</p>
</article></body></html>"""

ARXIV = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2401.00001v2</id>
    <published>2024-01-02T18:00:00Z</published>
    <title>Solar  sails for
      interstellar probes</title>
    <summary>  We study light sails pushed by lasers.  </summary>
    <author><name>Ada Lovelace</name></author>
    <author><name>Carl Sagan</name></author>
  </entry>
</feed>"""

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture
def web(monkeypatch: pytest.MonkeyPatch) -> Iterator[dict[str, Handler]]:
    """Routes by path; any host counts as public (DNS isn't needed in tests)."""
    routes: dict[str, Handler] = {}

    def respond(request: httpx.Request) -> httpx.Response:
        for prefix, handler in routes.items():
            if str(request.url).startswith(prefix) or request.url.path == prefix:
                return handler(request)
        return httpx.Response(404)

    async def public(url: str) -> None:
        if "127.0.0.1" in url or "localhost" in url:
            raise fetch.Unsafe("not public")

    monkeypatch.setattr(fetch, "check_public", public)
    monkeypatch.setattr(links, "ARXIV_GAP_SECONDS", 0.0)
    fetch.use_transport(httpx.MockTransport(respond))
    yield routes
    fetch.use_transport(None)


def html(body: str, status: int = 200) -> Handler:
    return lambda r: httpx.Response(status, text=body, headers={"content-type": "text/html"})


# ---------------------------------------------------------------- public addresses only


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:11434/api/tags",
        "http://localhost:5432/",
        "http://192.168.1.20/",
        "http://10.0.0.1/",
        "http://[::1]/",
        "http://169.254.169.254/latest/meta-data",
        "ftp://example.org/file",
    ],
)
async def test_only_public_web_addresses_are_read(url: str) -> None:
    with pytest.raises(fetch.Unsafe):
        await fetch.check_public(url)


async def test_a_public_address_is_allowed() -> None:
    await fetch.check_public(f"http://{PUBLIC}/page")


async def test_a_redirect_into_the_local_network_is_refused() -> None:
    def redirect(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "http://127.0.0.1:5432/"})

    fetch.use_transport(httpx.MockTransport(redirect))
    try:
        with pytest.raises(fetch.Unsafe):
            await fetch.fetch(f"http://{PUBLIC}/go", max_bytes=1000, seconds=5)
    finally:
        fetch.use_transport(None)


async def test_big_pages_are_cut_off(web: dict[str, Handler]) -> None:
    web["/big"] = lambda r: httpx.Response(200, content=b"x" * 5000)

    got = await fetch.fetch(f"http://{PUBLIC}/big", max_bytes=1000, seconds=5)

    assert (len(got.body), got.truncated) == (1000, True)


@pytest.mark.parametrize(
    ("status", "error"),
    [(404, fetch.Gone), (410, fetch.Gone), (403, fetch.Refused), (503, fetch.Unreachable)],
)
async def test_http_errors_say_what_happened(
    web: dict[str, Handler], status: int, error: type[Exception]
) -> None:
    web["/p"] = html("", status)

    with pytest.raises(error):
        await fetch.fetch(f"http://{PUBLIC}/p", max_bytes=1000, seconds=5)


# ---------------------------------------------------------------- reading


async def test_an_article_is_read_as_markdown_with_its_metadata(web: dict[str, Handler]) -> None:
    web["/ion"] = html(ARTICLE)

    info = await links.describe(f"http://{PUBLIC}/ion", "web", None, full=True)

    assert (info.status, info.title, info.site, info.year) == (
        "ok",
        "Ion drives explained",
        "Space Notes",
        2024,
    )
    assert info.authors == ["A Writer"]
    assert info.text is not None and "## Erosion" in info.text


async def test_plain_text_is_taken_as_it_is(web: dict[str, Handler]) -> None:
    web["/notes.md"] = lambda r: httpx.Response(
        200, text="# Notes\n\nSails.", headers={"content-type": "text/markdown"}
    )

    info = await links.describe(f"http://{PUBLIC}/notes.md", "web", None, full=True)

    assert (info.status, info.text, info.text_format) == ("ok", "# Notes\n\nSails.", "markdown")


async def test_a_page_with_no_readable_text(web: dict[str, Handler]) -> None:
    web["/app"] = html("<html><head><title>App</title></head><body><div id=root></div></body>")

    info = await links.describe(f"http://{PUBLIC}/app", "web", None, full=True)

    assert (info.status, info.text) == ("no_text", None)


async def test_an_arxiv_paper_comes_from_the_arxiv_api(web: dict[str, Handler]) -> None:
    web["https://export.arxiv.org/api/query"] = lambda r: httpx.Response(200, text=ARXIV)

    url = "https://arxiv.org/abs/2401.00001"
    info = await links.describe(url, "paper", "2401.00001", full=True)

    assert info.title == "Solar sails for interstellar probes"
    assert (info.site, info.year, info.published_at) == ("arXiv", 2024, "2024-01-02")
    assert info.authors == ["Ada Lovelace", "Carl Sagan"]
    assert info.text == info.abstract == "We study light sails pushed by lasers."


async def test_a_youtube_video_comes_from_oembed(web: dict[str, Handler]) -> None:
    web["https://www.youtube.com/oembed"] = lambda r: httpx.Response(
        200, json={"title": "How ion drives work", "author_name": "Space Channel"}
    )

    info = await links.describe("https://youtu.be/abc", "video", None, full=True)

    assert (info.status, info.title, info.site, info.authors) == (
        "metadata_only",
        "How ion drives work",
        "YouTube",
        ["Space Channel"],
    )


# ---------------------------------------------------------------- the ingest_node job


async def make_link(client: AsyncClient, url: str, **fields: Any) -> str:
    body = {"id": new_id(), "type": "source", "source_url": url} | fields
    response = await client.post("/api/nodes", json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


async def make_thought(client: AsyncClient, body: str) -> str:
    response = await client.post("/api/nodes", json={"id": new_id(), "type": "idea", "body": body})
    return str(response.json()["id"])


async def ingest(node_id: str) -> Job:
    async with get_sessionmaker()() as session, session.begin():
        await queue.enqueue(
            session,
            queue.JobSpec("ingest_node", {"node_id": node_id}, dedupe_key=f"ingest_node:{node_id}"),
        )

    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {"ingest_node": HANDLERS["ingest_node"]})
    while await worker.run_once():
        pass
    await worker.close()
    async with get_sessionmaker()() as session:
        jobs = await session.scalars(
            select(Job)
            .where(Job.kind == "ingest_node", Job.input["node_id"].as_string() == node_id)
            .order_by(Job.created_at.desc())
        )
        return jobs.first()  # type: ignore[return-value]


async def node_of(node_id: str) -> Node:
    async with get_sessionmaker()() as session:
        node = await session.get(Node, uuid.UUID(node_id))
        assert node is not None
        return node


async def extract_of(node_id: str) -> Extract | None:
    async with get_sessionmaker()() as session:
        return await session.get(Extract, uuid.UUID(node_id))


async def kinds_queued() -> list[str]:
    async with get_sessionmaker()() as session:
        rows = await session.scalars(select(Job.kind).where(Job.status == "queued"))
        return sorted(rows)


async def test_a_shared_article_is_read_into_the_brain(
    auth_client: AsyncClient, web: dict[str, Handler]
) -> None:
    web["/ion"] = html(ARTICLE)
    node_id = await make_link(auth_client, f"http://{PUBLIC}/ion")

    job = await ingest(node_id)

    assert job.status == "done" and job.output is not None
    assert job.output["status"] == "ok"
    node = await node_of(node_id)
    assert node.title == "Ion drives explained"  # it had none: the URL was its title
    meta = node.metadata_
    assert (meta["processed"], meta["site"], meta["year"], meta["kind"]) == (
        True,
        "Space Notes",
        2024,
        "web",
    )
    assert meta["ingest"]["status"] == "ok"
    extract = await extract_of(node_id)
    assert extract is not None and extract.format == "markdown" and "## Erosion" in extract.text
    assert await kinds_queued() == ["chunk_node"]  # the chunker's turn (P2-08)


async def test_a_title_you_gave_is_kept(auth_client: AsyncClient, web: dict[str, Handler]) -> None:
    web["/ion"] = html(ARTICLE)
    node_id = await make_link(auth_client, f"http://{PUBLIC}/ion", title="My reading")

    await ingest(node_id)

    node = await node_of(node_id)
    assert (node.title, node.metadata_["fetched_title"]) == ("My reading", "Ion drives explained")


async def test_reading_again_changes_nothing(
    auth_client: AsyncClient, web: dict[str, Handler]
) -> None:
    web["/ion"] = html(ARTICLE)
    node_id = await make_link(auth_client, f"http://{PUBLIC}/ion")
    await ingest(node_id)
    first = await extract_of(node_id)
    updated = (await node_of(node_id)).updated_at

    await ingest(node_id)

    again = await extract_of(node_id)
    assert again is not None and first is not None
    assert again.content_sha256 == first.content_sha256
    assert (await node_of(node_id)).updated_at == updated  # the person's time is untouched


async def test_a_thought_is_its_own_text(auth_client: AsyncClient) -> None:
    node_id = await make_thought(auth_client, "Sails pushed by lasers")

    job = await ingest(node_id)

    assert job.output == {"status": "ok", "chars": 22, "title": None}
    assert (await node_of(node_id)).metadata_["processed"] is True
    assert await extract_of(node_id) is None
    assert await kinds_queued() == ["chunk_node"]


async def test_a_gone_page_is_parked_with_the_reason(
    auth_client: AsyncClient, web: dict[str, Handler]
) -> None:
    node_id = await make_link(auth_client, f"http://{PUBLIC}/missing")

    job = await ingest(node_id)

    assert (job.status, job.error) == ("parked", "The page is gone (404).")
    assert (await node_of(node_id)).metadata_["processed"] is False


async def test_a_busy_site_is_tried_again_later(
    auth_client: AsyncClient, web: dict[str, Handler]
) -> None:
    web["/busy"] = html("", 503)
    node_id = await make_link(auth_client, f"http://{PUBLIC}/busy")

    job = await ingest(node_id)

    assert (job.status, job.attempts) == ("queued", 1)
    assert job.error == "The site is busy or having trouble (503)."


async def test_a_pdf_link_waits_for_pdf_reading(auth_client: AsyncClient) -> None:
    node_id = await make_link(auth_client, f"http://{PUBLIC}/paper.pdf")

    job = await ingest(node_id)

    meta = (await node_of(node_id)).metadata_
    assert job.status == "done" and meta["ingest"]["status"] == "waiting_pdf"
    assert meta["processed"] is False
    assert await kinds_queued() == []


async def test_an_edit_during_the_read_wins(
    auth_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    node_id = await make_link(auth_client, f"http://{PUBLIC}/ion")

    async def slow_read(url: str, kind: str | None, arxiv_id: str | None, *, full: bool) -> Any:
        # The person edits the link while the page is being read.
        async with get_sessionmaker()() as session, session.begin():
            await session.execute(
                update(Node).where(Node.id == uuid.UUID(node_id)).values(body="My note")
            )
        return links.LinkInfo(status="ok", url=url, title="Too late", text="Old text")

    monkeypatch.setattr(ingest_module, "describe", slow_read)

    job = await ingest(node_id)

    assert job.output == {"skipped": "changed"}
    assert await extract_of(node_id) is None
    assert (await node_of(node_id)).title != "Too late"


# ---------------------------------------------------------------- Phase 1's backlog


async def test_the_sweep_queues_captures_never_read_once(auth_client: AsyncClient) -> None:
    first = await make_thought(auth_client, "Old idea")
    second = await make_link(auth_client, f"http://{PUBLIC}/old")
    done = await make_thought(auth_client, "Already read")
    async with get_sessionmaker()() as session, session.begin():
        node = await session.get(Node, uuid.UUID(done))
        assert node is not None
        node.metadata_ = node.metadata_ | {"processed": True}
    gone = await make_thought(auth_client, "Deleted")
    await auth_client.delete(f"/api/nodes/{gone}")

    async with get_sessionmaker()() as session, session.begin():
        assert await queue.sweep_unprocessed(session) == 2
    async with get_sessionmaker()() as session, session.begin():
        assert await queue.sweep_unprocessed(session) == 0

    async with get_sessionmaker()() as session:
        inputs = sorted(str(j.input["node_id"]) for j in await session.scalars(select(Job)))
    assert inputs == sorted([first, second])


async def test_the_sweep_leaves_parked_and_pdf_links_alone(
    auth_client: AsyncClient, web: dict[str, Handler]
) -> None:
    pdf = await make_link(auth_client, f"http://{PUBLIC}/paper.pdf")
    missing = await make_link(auth_client, f"http://{PUBLIC}/missing")
    await ingest(pdf)
    await ingest(missing)

    async with get_sessionmaker()() as session, session.begin():
        assert await queue.sweep_unprocessed(session) == 0


# ---------------------------------------------------------------- only text edits unprocess


async def test_only_an_edit_to_the_text_unprocesses_a_capture(auth_client: AsyncClient) -> None:
    node_id = await make_thought(auth_client, "Sails")
    await ingest(node_id)

    await auth_client.patch(f"/api/nodes/{node_id}", json={"status": "archived"})
    assert (await node_of(node_id)).metadata_["processed"] is True

    await auth_client.patch(f"/api/nodes/{node_id}", json={"body": "Sails and lasers"})
    assert (await node_of(node_id)).metadata_["processed"] is False


async def test_a_new_address_forgets_the_old_pages_details(
    auth_client: AsyncClient, web: dict[str, Handler]
) -> None:
    web["/ion"] = html(ARTICLE)
    node_id = await make_link(auth_client, f"http://{PUBLIC}/ion")
    await ingest(node_id)

    await auth_client.patch(f"/api/nodes/{node_id}", json={"source_url": f"http://{PUBLIC}/other"})

    meta = (await node_of(node_id)).metadata_
    assert "site" not in meta and "ingest" not in meta and meta["processed"] is False


# ---------------------------------------------------------------- the capture sheet's preview


async def test_preview_gives_title_source_and_year(
    auth_client: AsyncClient, web: dict[str, Handler]
) -> None:
    calls = 0

    def counted(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return html(ARTICLE)(request)

    web["/ion"] = counted
    url = f"http://{PUBLIC}/ion"

    first = (await auth_client.get("/api/links/preview", params={"url": url})).json()
    await auth_client.get("/api/links/preview", params={"url": url})

    assert first == {
        "url": url,
        "kind": "web",
        "found": True,
        "title": "Ion drives explained",
        "site": "Space Notes",
        "year": 2024,
        "authors": ["A Writer"],
    }
    assert calls == 1  # cached


async def test_preview_of_an_unreadable_link_is_empty_not_an_error(
    auth_client: AsyncClient, web: dict[str, Handler]
) -> None:
    response = await auth_client.get(
        "/api/links/preview", params={"url": f"http://{PUBLIC}/missing-page"}
    )

    assert response.status_code == 200
    assert response.json()["found"] is False and response.json()["title"] is None


async def test_preview_never_reads_the_laptop_itself(auth_client: AsyncClient) -> None:
    body = (
        await auth_client.get("/api/links/preview", params={"url": "http://127.0.0.1:11434/"})
    ).json()

    assert body["found"] is False


async def test_preview_needs_a_web_address(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/api/links/preview", params={"url": "ftp://x.org/a"})

    assert response.status_code == 422
