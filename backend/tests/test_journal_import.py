"""Importing journal files (P2-18, D-084)."""

from datetime import UTC, date, datetime, time, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.db import get_sessionmaker
from app.ingest import journal
from app.models import Edge, Job, Node
from app.services.journal_import import Imported, import_file

TZ = timezone(timedelta(hours=1))
MODIFIED = datetime(2024, 5, 2, 22, 30, tzinfo=UTC)


def parse(filename: str, text: str, modified: datetime | None = MODIFIED) -> journal.JournalFile:
    entry = journal.parse_entry(filename, text, modified, TZ)
    assert entry is not None
    return entry


# ---------------------------------------------------------------- dates, titles, ids


def test_the_file_name_dates_an_entry_first() -> None:
    entry = parse("2024-03-14.md", "# 2 May 2024\nA long day.")
    assert entry.dated_by == "file_name"
    assert entry.written_at == datetime(2024, 3, 14, 12, tzinfo=TZ)  # no time: noon
    assert not entry.has_time
    assert entry.title == "14 Mar 2024"
    assert entry.body == "# 2 May 2024\nA long day."  # another date stays in the text


def test_a_time_in_the_file_name_gives_the_part_of_the_day() -> None:
    entry = parse("2024-03-14 21-40 rain.txt", "Rain all evening.")
    assert entry.written_at == datetime(2024, 3, 14, 21, 40, tzinfo=TZ)
    assert entry.title == "Evening, 14 Mar 2024"
    assert parse("2024-03-14_0715.md", "x").written_at.time() == time(12)  # not a time
    assert parse("2024-03-14T07.15.md", "x").title == "Morning, 14 Mar 2024"


def test_a_heading_repeating_the_file_names_date_is_dropped() -> None:
    entry = parse("2024-03-14.md", "# Thursday 14 March 2024, 21:40\n\nRain all evening.")
    assert entry.body == "Rain all evening."
    assert entry.has_time and entry.title == "Evening, 14 Mar 2024"


@pytest.mark.parametrize(
    ("first_line", "day", "clock"),
    [
        ("# 14 March 2024", date(2024, 3, 14), None),
        ("## Thursday, 14 March 2024", date(2024, 3, 14), None),
        ("14/03/2024", date(2024, 3, 14), None),  # day first
        ("2024-03-14 07:15", date(2024, 3, 14), time(7, 15)),
        ("# March 14, 2024 9:40pm", date(2024, 3, 14), time(21, 40)),
    ],
)
def test_a_leading_date_line_dates_an_entry(first_line: str, day: date, clock: time | None) -> None:
    entry = parse("evening thoughts.md", f"\n{first_line}\nWent for a walk.")
    assert entry.dated_by == "heading"
    assert entry.written_at.date() == day
    assert entry.has_time is (clock is not None)
    if clock:
        assert entry.written_at.time() == clock
    assert entry.body == "Went for a walk."


@pytest.mark.parametrize(
    "first_line",
    ["# Thoughts on March", "# March 2024", "Walked 2024 steps today", "# On the 14th"],
)
def test_a_first_line_that_isnt_only_a_date_doesnt_date_it(first_line: str) -> None:
    entry = parse("thoughts.md", f"{first_line}\nMore.")
    assert entry.dated_by == "modified"
    assert entry.written_at == datetime(2024, 5, 2, 12, tzinfo=TZ)  # 23:30 local, that day
    assert entry.title == "2 May 2024"
    assert entry.body.startswith(first_line)


def test_nothing_to_date_it_by() -> None:
    assert journal.parse_entry("thoughts.md", "No date here.", None, TZ) is None


def test_impossible_dates_in_a_file_name_are_ignored() -> None:
    assert parse("2024-02-31.md", "x").dated_by == "modified"


def test_the_id_comes_from_the_file_name_and_the_day() -> None:
    a = parse("2024-03-14.md", "First version.")
    b = parse("journal/2024-03-14.MD", "# 14 March 2024, 08:00\nEdited later.")
    assert a.entry_id == b.entry_id  # same name (any folder, any case), same day
    assert parse("2024-03-15.md", "x").entry_id != a.entry_id


def test_text_is_read_whatever_its_encoding() -> None:
    assert journal.read_text("\ufeffCafé\r\nnext".encode()) == "Café\nnext"
    assert journal.read_text("Café".encode("cp1252")) == "Café"
    assert journal.reader_for("C:\\notes\\2024-03-14.TXT") is journal.read_text
    assert journal.reader_for("scan.jpg") is None


# ---------------------------------------------------------------- the import


async def run(
    filename: str, text: str, *, dry_run: bool = False, modified: datetime | None = MODIFIED
) -> Imported:
    async with get_sessionmaker()() as session:
        result = await import_file(
            session, filename, text.encode(), modified, dry_run=dry_run, tz=TZ
        )
        await (session.rollback() if dry_run else session.commit())
    return result


async def nodes() -> list[Node]:
    async with get_sessionmaker()() as session:
        return list(await session.scalars(select(Node).order_by(Node.created_at)))


async def ingest_jobs() -> list[Job]:
    async with get_sessionmaker()() as session:
        return list(await session.scalars(select(Job).where(Job.kind == "ingest_node")))


async def test_a_file_becomes_a_private_entry_waiting_to_be_read() -> None:
    result = await run("2024-03-14.md", "Rain all evening. [[Plasma propulsion]]")
    assert result.outcome == "created"
    [node] = await nodes()
    assert node.id == result.node_id
    assert node.type == "journal_entry" and node.private and node.status == "active"
    assert node.title == "14 Mar 2024"
    assert node.created_at == datetime(2024, 3, 14, 12, tzinfo=TZ)
    assert node.metadata_ == {
        "processed": False,
        "imported": {"file": "2024-03-14.md", "dated_by": "file_name", "time": False},
    }
    [job] = await ingest_jobs()
    assert job.input == {"node_id": str(node.id)}
    async with get_sessionmaker()() as session:  # not in the graph until distilled
        assert not list(await session.scalars(select(Edge)))


async def test_importing_again_updates_never_duplicates() -> None:
    first = await run("2024-03-14.md", "Rain all evening.")
    async with get_sessionmaker()() as session:  # it was read since
        node = await session.get(Node, first.node_id)
        assert node is not None
        node.metadata_ = {**node.metadata_, "processed": True}
        await session.execute(update(Job).values(status="done"))
        await session.commit()

    again = await run("2024-03-14.md", "Rain all evening.")
    assert again.outcome == "unchanged"
    assert len(await ingest_jobs()) == 1

    edited = await run("2024-03-14.md", "Rain all evening, then stars.")
    assert edited.outcome == "updated" and edited.node_id == first.node_id
    [node] = await nodes()
    assert node.body == "Rain all evening, then stars."
    assert node.metadata_["processed"] is False  # read again
    assert node.title == "14 Mar 2024"
    assert len(await ingest_jobs()) == 2


async def test_a_dry_run_writes_nothing() -> None:
    result = await run("2024-03-14.md", "Rain.", dry_run=True)
    assert result.outcome == "created" and result.title == "14 Mar 2024"
    assert await nodes() == [] and await ingest_jobs() == []


async def test_an_entry_deleted_in_spark_stays_deleted() -> None:
    first = await run("2024-03-14.md", "Rain.")
    async with get_sessionmaker()() as session:
        node = await session.get(Node, first.node_id)
        assert node is not None
        node.deleted_at = datetime.now(UTC)
        await session.commit()
    result = await run("2024-03-14.md", "Rain again.")
    assert result.outcome == "skipped" and result.reason == "Deleted in Spark, so it stays out."
    [node] = await nodes()
    assert node.body == "Rain."


@pytest.mark.parametrize(
    ("filename", "text", "reason"),
    [
        ("scan.jpg", "x", "Spark imports .markdown, .md, .txt files."),
        ("thoughts.md", "No date.", "No date in its name, its first line or the file."),
        ("2024-03-14.md", "# 14 March 2024\n\n", "Nothing written in it."),
    ],
)
async def test_files_it_cant_import_are_skipped_with_a_reason(
    filename: str, text: str, reason: str
) -> None:
    result = await run(filename, text, modified=None)
    assert (result.outcome, result.reason) == ("skipped", reason)
    assert await nodes() == []


# ---------------------------------------------------------------- the API


async def test_the_api_imports_a_raw_file_and_it_syncs_down(auth_client: AsyncClient) -> None:
    body = b"# 14 March 2024, 21:40\nRain all evening."
    params = {"filename": "evening.md", "modified": "2024-05-02T22:30:00Z", "dry_run": "true"}
    dry = await auth_client.post("/api/ingest/journal-import", params=params, content=body)
    assert dry.status_code == 200, dry.text
    assert dry.json()["outcome"] == "created" and dry.json()["dry_run"] is True
    assert await nodes() == []

    params["dry_run"] = "false"
    response = await auth_client.post("/api/ingest/journal-import", params=params, content=body)
    assert response.status_code == 200, response.text
    out = response.json()
    assert out["outcome"] == "created" and out["dated_by"] == "heading"
    assert out["title"] == "Evening, 14 Mar 2024"

    pulled = (await auth_client.get("/api/sync/pull")).json()["changes"]
    [row] = [c["row"] for c in pulled if c["table"] == "nodes"]
    assert row["id"] == out["node_id"] and row["private"] is True
    assert row["body"] == "Rain all evening."


async def test_the_api_refuses_a_file_over_2_mb(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        "/api/ingest/journal-import",
        params={"filename": "2024-03-14.md"},
        content=b"x" * (journal.MAX_IMPORT_BYTES + 1),
    )
    assert response.status_code == 422
    assert await nodes() == []


async def test_the_api_needs_auth(client: AsyncClient) -> None:
    response = await client.post(
        "/api/ingest/journal-import", params={"filename": "2024-03-14.md"}, content=b"x"
    )
    assert response.status_code == 401
