"""PDFs and attachments (P2-09, D-075): reading, uploads, ingestion, sync, priority, progress.

PDFs are made with pymupdf itself; the web is a mock transport and Ollama a fake one.
"""

import hashlib
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pymupdf
import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.api import llm as llm_api
from app.config import get_settings
from app.db import get_sessionmaker
from app.ingest import links
from app.ingest.chunker import chunk
from app.ingest.pdf import NeedsOcr, NotAPdf, pages_of, read_pdf
from app.models import Attachment, Extract, Job, Node
from app.models.jobs import PRIORITY_BACKGROUND, PRIORITY_LOWEST
from app.services import ai_status
from app.services import attachments as files
from app.services import jobs as queue
from app.worker import tasks  # noqa: F401 (registers the handlers)
from app.worker.handlers import HANDLERS
from app.worker.runner import Worker
from app.worker.tasks import summarise_node as summarise_module
from tests.factories import syncable
from tests.test_ingest import ARXIV, PUBLIC, Handler, web
from tests.test_pipeline import FakeOllama, ollama
from tests.test_sync import at, change, push
from tests.test_sync_phase2 import attachment_row, node_row

# Fixtures shared with the ingestion and pipeline tests: the mock web and the fake Ollama.
SHARED_FIXTURES = (web, ollama)


def sentence(i: int) -> str:
    return f"Sentence {i} explains how ion thrusters trade thrust for efficiency in space."


def make_pdf(pages: list[str], *, title: str | None = None) -> bytes:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_textbox(pymupdf.Rect(50, 50, 560, 800), text, fontsize=8)
    if title:
        doc.set_metadata({"title": title})
    return bytes(doc.tobytes())


def book(pages: int, sentences: int = 14) -> bytes:
    return make_pdf(
        [" ".join(sentence(p * 100 + i) for i in range(sentences)) for p in range(pages)]
    )


def scanned(pages: int = 3) -> bytes:
    doc = pymupdf.open()
    for _ in range(pages):
        page = doc.new_page()
        page.draw_rect(pymupdf.Rect(50, 50, 500, 700), color=(0, 0, 0), fill=(0.8, 0.8, 0.8))
    return bytes(doc.tobytes())


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield tmp_path
    monkeypatch.undo()
    get_settings.cache_clear()


def pdf_route(data: bytes) -> Handler:
    return lambda r: httpx.Response(200, content=data, headers={"content-type": "application/pdf"})


async def run_jobs(*kinds: str) -> list[Job]:
    """Run every queued job of these kinds (and what they queue of them), oldest first."""

    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {k: HANDLERS[k] for k in kinds})
    while await worker.run_once():
        pass
    await worker.close()
    async with get_sessionmaker()() as session:
        rows = await session.scalars(
            select(Job).where(Job.kind.in_(kinds)).order_by(Job.created_at)
        )
        return list(rows)


async def node_of(node_id: str | uuid.UUID) -> Node:
    async with get_sessionmaker()() as session:
        node = await session.get(Node, uuid.UUID(str(node_id)))
        assert node is not None
        return node


async def attachment_of(attachment_id: str | uuid.UUID) -> Attachment:
    async with get_sessionmaker()() as session:
        row = await session.get(Attachment, uuid.UUID(str(attachment_id)))
        assert row is not None
        return row


async def queued_jobs() -> list[Job]:
    async with get_sessionmaker()() as session:
        return list(await session.scalars(select(Job).where(Job.status == "queued")))


async def finish_jobs() -> None:
    async with get_sessionmaker()() as session, session.begin():
        await session.execute(update(Job).values(status="done"))


async def capture_pdf(client: AsyncClient, data: bytes, **node: Any) -> tuple[str, str]:
    """A PDF captured on the phone: a source without an address, plus its attachment row."""
    row = node_row("Solar sails", type="source", **node)
    attachment = attachment_row(row["id"], size_bytes=len(data), sha256=sha(data))
    result = await push(client, change("nodes", row), change("attachments", attachment))
    assert len(result["accepted"]) == 2, result
    return row["id"], attachment["id"]


async def upload(client: AsyncClient, attachment_id: str, data: bytes) -> httpx.Response:
    return await client.put(
        f"/api/attachments/{attachment_id}/file",
        content=data,
        headers={"content-type": "application/pdf"},
    )


# ---------------------------------------------------------------- reading a PDF


def test_pages_keep_their_numbers_even_around_an_empty_page() -> None:
    first, third = sentence(1), sentence(3)
    data = make_pdf([first, "", third], title="Sails")

    pdf = read_pdf(data)

    assert (pdf.page_count, pdf.title) == (3, "Sails")
    assert pages_of(pdf.extract) == [(1, first), (3, third)]


def test_lines_join_into_paragraphs_and_hyphenated_words_are_joined() -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Light sails ride on photon pres-", fontsize=11)
    page.insert_text((72, 86), "sure from a state-of-the-art laser.", fontsize=11)

    pdf = read_pdf(bytes(doc.tobytes()))

    assert pdf.pages == ["Light sails ride on photon pressure from a state-of-the-art laser."]


def test_a_scanned_pdf_needs_ocr() -> None:
    with pytest.raises(NeedsOcr, match="Needs OCR"):
        read_pdf(scanned())


def test_broken_and_locked_pdfs_cant_be_read() -> None:
    locked = pymupdf.open(stream=make_pdf(["Secret text on this page."]), filetype="pdf")
    data = bytes(
        locked.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="pw", owner_pw="pw")
    )

    with pytest.raises(NotAPdf, match="password"):
        read_pdf(data)
    with pytest.raises(NotAPdf, match="damaged"):
        read_pdf(b"%PDF-1.7 this is not really a pdf")


def test_page_numbers_become_chunk_locators() -> None:
    pages = pages_of(read_pdf(book(12)).extract)

    chunks = chunk(pages)

    assert len(chunks) > 2
    first = chunks[0].locator or {}
    assert first.get("page") == 1 or first.get("pages", [0])[0] == 1
    last = chunks[-1].locator or {}
    assert last.get("page") == 12 or last.get("pages", [0, 0])[1] == 12


# ---------------------------------------------------------------- uploads


async def test_uploads_wait_until_the_laptop_has_a_data_dir(
    auth_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DATA_DIR", raising=False)
    monkeypatch.setattr(get_settings(), "data_dir", None)
    data = make_pdf(["Some text on a page."])
    _, attachment_id = await capture_pdf(auth_client, data)

    response = await upload(auth_client, attachment_id, data)

    assert response.status_code == 503
    assert "DATA_DIR" in response.json()["detail"]


async def test_a_file_needs_its_row_first(auth_client: AsyncClient, data_dir: Path) -> None:
    response = await upload(auth_client, str(uuid.uuid4()), b"%PDF-")

    assert response.status_code == 404
    assert "syncs before its file" in response.json()["detail"]


async def test_an_upload_is_stored_by_content_and_queues_its_reading(
    auth_client: AsyncClient, data_dir: Path
) -> None:
    data = make_pdf(["Light sails ride on photon pressure."])
    node_id, attachment_id = await capture_pdf(auth_client, data)
    await finish_jobs()

    response = await upload(auth_client, attachment_id, data)

    assert response.status_code == 200, response.text
    path = f"attachments/{sha(data)}.pdf"
    assert response.json()["storage_path"] == path
    assert (data_dir / path).read_bytes() == data
    assert [(j.kind, j.dedupe_key) for j in await queued_jobs()] == [
        ("ingest_node", f"ingest_node:{node_id}:file")
    ]
    assert not list((data_dir / "attachments" / ".incoming").iterdir())
    downloaded = await auth_client.get(f"/api/attachments/{attachment_id}/file")
    assert (downloaded.status_code, downloaded.content) == (200, data)


async def test_a_file_that_doesnt_match_its_row_is_refused(
    auth_client: AsyncClient, data_dir: Path
) -> None:
    data = make_pdf(["Light sails ride on photon pressure."])
    _, attachment_id = await capture_pdf(auth_client, data)
    other = bytearray(data)
    other[-20] ^= 1  # same size, different content

    response = await upload(auth_client, attachment_id, bytes(other))
    too_big = await upload(auth_client, attachment_id, data + b" ")

    assert response.status_code == 422
    assert "doesn't match" in response.json()["detail"]
    assert too_big.status_code == 422
    assert (await attachment_of(attachment_id)).storage_path is None
    assert not list((data_dir / "attachments").glob("*.pdf"))
    assert not list((data_dir / "attachments" / ".incoming").iterdir())


async def test_the_same_file_twice_is_stored_once(auth_client: AsyncClient, data_dir: Path) -> None:
    data = make_pdf(["Light sails ride on photon pressure."])
    _, first = await capture_pdf(auth_client, data)
    _, second = await capture_pdf(auth_client, data)

    await upload(auth_client, first, data)
    response = await upload(auth_client, second, data)
    again = await upload(auth_client, second, data)

    assert response.status_code == again.status_code == 200
    assert (await attachment_of(second)).storage_path == f"attachments/{sha(data)}.pdf"
    assert len(list((data_dir / "attachments").glob("*.pdf"))) == 1


# ---------------------------------------------------------------- ingestion


async def test_a_pdf_waits_for_its_file_then_is_read_with_page_numbers(
    auth_client: AsyncClient, data_dir: Path
) -> None:
    data = book(4)
    node_id, attachment_id = await capture_pdf(auth_client, data, body="Read for the sails idea")

    await run_jobs("ingest_node")
    waiting = (await node_of(node_id)).metadata_
    assert (waiting["kind"], waiting["ingest"]["status"], waiting["processed"]) == (
        "pdf",
        "waiting_file",
        False,
    )
    assert [j.kind for j in await queued_jobs()] == []

    await upload(auth_client, attachment_id, data)
    ingest = (await run_jobs("ingest_node"))[-1]

    meta = (await node_of(node_id)).metadata_
    assert ingest.status == "done" and ingest.output is not None
    assert ingest.output["pages"] == 4
    assert (meta["ingest"]["status"], meta["processed"], meta["pdf"]) == ("ok", True, {"pages": 4})
    async with get_sessionmaker()() as session:
        extract = await session.get(Extract, uuid.UUID(node_id))
    assert extract is not None and extract.format == "pdf"
    assert extract.text.count("\f") == 3

    await run_jobs("chunk_node")
    async with get_sessionmaker()() as session:
        from app.models import Chunk

        chunks = list(
            await session.scalars(
                select(Chunk).where(Chunk.node_id == uuid.UUID(node_id)).order_by(Chunk.seq)
            )
        )
    starts = [c.locator.get("page") or c.locator["pages"][0] for c in chunks if c.locator]
    assert starts[0] == 1 and starts == sorted(starts)
    assert "Your note" in chunks[-1].text  # the note comes last, with no page


async def test_a_scanned_pdf_is_parked_as_needing_ocr(
    auth_client: AsyncClient, data_dir: Path
) -> None:
    data = scanned()
    node_id, attachment_id = await capture_pdf(auth_client, data)
    await finish_jobs()
    await upload(auth_client, attachment_id, data)

    job = (await run_jobs("ingest_node"))[-1]

    assert job.status == "parked"
    assert job.error is not None and job.error.startswith("Needs OCR")
    meta = (await node_of(node_id)).metadata_
    assert (meta["ingest"]["status"], meta["processed"]) == ("needs_ocr", True)
    assert [j.kind for j in await queued_jobs()] == []


async def test_a_pdf_link_is_downloaded_kept_and_read(
    auth_client: AsyncClient, web: dict[str, Handler], data_dir: Path
) -> None:
    data = make_pdf(["Light sails ride on photon pressure."], title="Sails")
    web["/papers/sails.pdf"] = pdf_route(data)
    row = node_row(f"http://{PUBLIC}/papers/sails.pdf", type="source")
    row["source_url"] = row["title"]
    await push(auth_client, change("nodes", row))

    job = (await run_jobs("ingest_node"))[-1]

    assert job.status == "done", job.error
    node = await node_of(row["id"])
    assert node.title == "Sails"  # the link had only its address for a title
    assert node.metadata_["pdf"] == {"pages": 1}
    async with get_sessionmaker()() as session:
        kept = list(await session.scalars(select(Attachment)))
    assert [(a.filename, a.origin_device, a.sha256) for a in kept] == [
        ("sails.pdf", "laptop", sha(data))
    ]
    assert kept[0].id == uuid.uuid5(files.DOWNLOADS_NAMESPACE, f"{row['id']}/{sha(data)}")
    assert (data_dir / str(kept[0].storage_path)).read_bytes() == data

    await finish_jobs()
    await run_jobs_again(row["id"])
    async with get_sessionmaker()() as session:
        assert len(list(await session.scalars(select(Attachment)))) == 1  # read again: same row


async def run_jobs_again(node_id: str) -> None:
    async with get_sessionmaker()() as session, session.begin():
        await queue.enqueue(session, queue.JobSpec("ingest_node", {"node_id": node_id}))
    await run_jobs("ingest_node")


async def test_a_pdf_link_without_save_pdf_is_read_but_not_kept(
    auth_client: AsyncClient, web: dict[str, Handler], data_dir: Path
) -> None:
    web["/sails.pdf"] = pdf_route(make_pdf(["Light sails ride on photon pressure."]))
    row = node_row("Sails", type="source", source_url=f"http://{PUBLIC}/sails.pdf")
    row["metadata"] = {"save_pdf": False}
    await push(auth_client, change("nodes", row))

    job = (await run_jobs("ingest_node"))[-1]

    assert job.status == "done"
    assert (await node_of(row["id"])).metadata_["pdf"] == {"pages": 1}
    async with get_sessionmaker()() as session:
        assert list(await session.scalars(select(Attachment))) == []


async def test_a_pdf_over_50_mb_keeps_the_link_only(
    auth_client: AsyncClient,
    web: dict[str, Handler],
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(links, "MAX_ATTACHMENT_BYTES", 100)
    web["/big.pdf"] = pdf_route(make_pdf(["Light sails ride on photon pressure."]))
    row = node_row("Big", type="source", source_url=f"http://{PUBLIC}/big.pdf")
    await push(auth_client, change("nodes", row))

    job = (await run_jobs("ingest_node"))[-1]

    assert job.status == "parked"
    assert job.error == "The PDF is over 50 MB, so Spark keeps the link only."
    assert (await node_of(row["id"])).metadata_["ingest"]["status"] == "too_big"


def arxiv_routes(web: dict[str, Handler], pdf: Handler | None) -> None:
    web["https://export.arxiv.org/api/query"] = lambda r: httpx.Response(
        200, text=ARXIV, headers={"content-type": "application/atom+xml"}
    )
    if pdf is not None:
        web["https://arxiv.org/pdf/2401.00001"] = pdf


def arxiv_link(**metadata: Any) -> dict[str, Any]:
    row = node_row(
        "https://arxiv.org/abs/2401.00001",
        type="source",
        source_url="https://arxiv.org/abs/2401.00001",
    )
    row["metadata"] = metadata
    return row


async def test_an_arxiv_paper_saves_its_pdf_when_asked(
    auth_client: AsyncClient, web: dict[str, Handler], data_dir: Path
) -> None:
    data = book(3)
    arxiv_routes(web, pdf_route(data))
    row = arxiv_link(save_pdf=True)
    await push(auth_client, change("nodes", row))

    job = (await run_jobs("ingest_node"))[-1]

    assert job.status == "done", job.error
    node = await node_of(row["id"])
    assert node.title == "Solar sails for interstellar probes"
    assert node.metadata_["abstract"] == "We study light sails pushed by lasers."
    assert node.metadata_["pdf"] == {"pages": 3}
    async with get_sessionmaker()() as session:
        extract = await session.get(Extract, uuid.UUID(row["id"]))
        kept = list(await session.scalars(select(Attachment)))
    assert extract is not None and extract.format == "pdf"
    assert [a.filename for a in kept] == ["arXiv 2401.00001.pdf"]


async def test_an_arxiv_paper_keeps_its_abstract_when_its_pdf_cant_be_had(
    auth_client: AsyncClient, web: dict[str, Handler], data_dir: Path
) -> None:
    arxiv_routes(web, None)  # the PDF is a 404
    row = arxiv_link(save_pdf=True)
    await push(auth_client, change("nodes", row))

    job = (await run_jobs("ingest_node"))[-1]

    assert job.status == "done"
    meta = (await node_of(row["id"])).metadata_
    assert (meta["ingest"]["status"], meta["ingest"]["pdf"]) == ("ok", "The page is gone (404).")
    async with get_sessionmaker()() as session:
        extract = await session.get(Extract, uuid.UUID(row["id"]))
    assert extract is not None and extract.text == "We study light sails pushed by lasers."


async def test_an_arxiv_paper_without_save_pdf_reads_only_its_abstract(
    auth_client: AsyncClient, web: dict[str, Handler], data_dir: Path
) -> None:
    arxiv_routes(web, lambda r: pytest.fail("the PDF wasn't asked for"))
    row = arxiv_link()
    await push(auth_client, change("nodes", row))

    job = (await run_jobs("ingest_node"))[-1]

    assert job.status == "done"
    assert "pdf" not in (await node_of(row["id"])).metadata_


async def test_the_sweep_queues_links_left_waiting_for_a_pdf_once() -> None:
    meta = {"processed": False, "kind": "pdf", "ingest": {"status": "waiting_pdf", "at": at(0)}}
    node = Node(
        **syncable(type="source", title="Old PDF", source_url="https://e.org/a.pdf", metadata_=meta)
    )
    async with get_sessionmaker()() as session, session.begin():
        session.add(node)
        session.add(
            Job(
                kind="ingest_node",
                status="done",
                input={"node_id": str(node.id)},
                dedupe_key=f"ingest_node:{node.id}",
            )
        )

    async with get_sessionmaker()() as session, session.begin():
        first = await queue.sweep_unprocessed(session)
    async with get_sessionmaker()() as session, session.begin():
        second = await queue.sweep_unprocessed(session)

    assert (first, second) == (1, 0)


# ---------------------------------------------------------------- sync


async def test_save_pdf_is_the_one_metadata_key_a_device_sets(auth_client: AsyncClient) -> None:
    row = arxiv_link(save_pdf=True, processed=True, kind="video", summary="mine")
    await push(auth_client, change("nodes", row))

    meta = (await node_of(row["id"])).metadata_

    assert meta == {
        "processed": False,
        "save_pdf": True,
        "kind": "paper",
        "arxiv_id": "2401.00001",
    }


async def test_ticking_save_pdf_later_reads_the_link_again(auth_client: AsyncClient) -> None:
    row = arxiv_link(save_pdf=False)
    await push(auth_client, change("nodes", row))
    await finish_jobs()

    edited = row | {"updated_at": at(5), "metadata": {"save_pdf": True}}
    await push(auth_client, change("nodes", edited))

    assert [j.kind for j in await queued_jobs()] == ["ingest_node"]
    assert (await node_of(row["id"])).metadata_["save_pdf"] is True


async def test_a_link_cant_become_a_file_or_a_file_a_link(auth_client: AsyncClient) -> None:
    link = arxiv_link()
    pdf = node_row("Sails", type="source")
    await push(auth_client, change("nodes", link), change("nodes", pdf))

    result = await push(
        auth_client,
        change("nodes", link | {"updated_at": at(5), "source_url": None}),
        change("nodes", pdf | {"updated_at": at(5), "source_url": "https://e.org/a.pdf"}),
    )

    assert [r["reason"] for r in result["rejected"]] == [
        "A link keeps a web address, and a PDF can't gain one."
    ] * 2


# ---------------------------------------------------------------- priority and progress


async def chunked_pdf(pages: int) -> uuid.UUID:
    data = book(pages, sentences=4)
    pdf = read_pdf(data)
    node = Node(
        **syncable(
            type="source",
            title="Book",
            metadata_={"processed": True, "kind": "pdf", "pdf": {"pages": pages}},
        )
    )
    async with get_sessionmaker()() as session, session.begin():
        session.add(node)
        await session.flush()
        session.add(
            Extract(
                node_id=node.id,
                format="pdf",
                text=pdf.extract,
                content_sha256=sha(pdf.extract.encode()),
                char_count=len(pdf.extract),
                fetched_at=datetime.now(UTC),
            )
        )
        await queue.enqueue(session, queue.JobSpec("chunk_node", {"node_id": str(node.id)}))
    await run_jobs("chunk_node")
    return node.id


@pytest.mark.parametrize(("pages", "priority"), [(30, PRIORITY_BACKGROUND), (31, PRIORITY_LOWEST)])
async def test_a_big_pdfs_summary_runs_after_everything_else(pages: int, priority: int) -> None:
    await chunked_pdf(pages)

    summaries = [j for j in await queued_jobs() if j.kind == "summarise_node"]

    assert [j.priority for j in summaries] == [priority]


async def test_summarising_a_pdf_reports_its_page_then_clears_it(
    ollama: FakeOllama,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node_id = await chunked_pdf(12)
    seen: list[dict[str, int] | None] = []
    set_reading = summarise_module._set_reading

    async def spy(node: uuid.UUID, reading: dict[str, int] | None) -> None:
        seen.append(reading)
        await set_reading(node, reading)
        if reading is not None:
            assert (await node_of(node)).metadata_["reading"] == reading

    monkeypatch.setattr(summarise_module, "_set_reading", spy)

    await run_jobs("summarise_node")

    pages = [r["page"] for r in seen if r is not None]
    assert pages and pages == sorted(pages) and pages[0] == 1
    assert {r["pages"] for r in seen if r is not None} == {12}
    meta = (await node_of(node_id)).metadata_
    assert "reading" not in meta and meta["summary"]


async def test_the_ai_status_shows_the_page_being_read(
    auth_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def up(root: str) -> bool:
        return True

    llm_api._ollama_cache.clear()
    monkeypatch.setattr(llm_api, "ollama_reachable", up)
    node = Node(
        **syncable(
            type="source",
            title="Book",
            metadata_={"pdf": {"pages": 400}, "reading": {"page": 120, "pages": 400}},
        )
    )
    async with get_sessionmaker()() as session, session.begin():
        session.add(node)
        await ai_status.announce(session, ["summarise_node"], ["summarise_node"])
        session.add(
            Job(
                kind="summarise_node",
                status="running",
                input={"node_id": str(node.id)},
                started_at=datetime.now(UTC),
            )
        )

    response = await auth_client.get("/api/llm/status")

    assert response.json()["current_job"]["progress"] == {"page": 120, "pages": 400}


async def test_a_long_summary_works_in_slices_back_in_the_queue_between_them(
    ollama: FakeOllama,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(summarise_module, "SLICE_SECONDS", 0.0)
    node_id = await chunked_pdf(12)
    await finish_jobs()  # leave only the summary
    async with get_sessionmaker()() as session, session.begin():
        await queue.enqueue(session, queue.JobSpec("summarise_node", {"node_id": str(node_id)}))

    async def up() -> bool:
        return True

    worker = Worker(get_sessionmaker(), up, {"summarise_node": HANDLERS["summarise_node"]})
    assert await worker.run_once()
    await worker.close()

    async with get_sessionmaker()() as session:
        job = await session.scalar(select(Job).where(Job.status != "done"))
        from app.models import Chunk

        summarised = await session.scalars(
            select(Chunk.summary).where(Chunk.node_id == node_id, Chunk.kind == "content")
        )
        done = [s for s in summarised if s]
    # Back in the queue after one part, untouched otherwise: it resumes where it stopped.
    assert job is not None and (job.status, job.attempts) == ("queued", 0)
    assert len(done) == 1
    assert (await node_of(node_id)).metadata_["reading"]["pages"] == 12

    jobs = await run_jobs("summarise_node")
    assert {j.status for j in jobs} == {"done"}
    assert (await node_of(node_id)).metadata_["summary"]
    assert "reading" not in (await node_of(node_id)).metadata_
