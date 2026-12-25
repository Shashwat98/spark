"""Export and backup (P1-18, D-031)."""

import asyncio
import csv
import json
import shutil
import subprocess
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from subprocess import CompletedProcess
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from httpx import AsyncClient
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings
from app.db import get_engine
from app.export import render, service
from app.export.dump import DumpError, DumpTarget, dump_name, pg_dump, prune
from app.export.schedule import is_due
from app.models import Event, Metric
from tests.api import make_area, make_metric, make_tracker, new_id

# --- Fixtures ---------------------------------------------------------------------------


@pytest.fixture
def export_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """EXPORT_DIR pointed at a temporary folder, for this test only, and DATA_DIR at an
    empty one, so PDFs saved on this laptop don't show up in the export's counts."""
    folder = tmp_path / "spark-export"
    monkeypatch.setenv("EXPORT_DIR", str(folder))
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "spark-data"))
    get_settings.cache_clear()
    yield folder
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
def fake_dump(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """pg_dump replaced by a stand-in that writes a few bytes (no Docker needed)."""
    written: list[Path] = []

    def dump(dest: Path, _target: DumpTarget) -> int:
        dest.write_bytes(b"PGDMP fake")
        written.append(dest)
        return 10

    monkeypatch.setattr(service, "pg_dump", dump)
    return written


def read_csv(path: Path) -> list[dict[str, str]]:
    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "CSV should start with a UTF-8 BOM for Excel"
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def front_matter(path: Path) -> tuple[dict[str, Any], str]:
    """Parse the export's front matter: each line is `key: <JSON value>`."""
    content = path.read_text(encoding="utf-8")
    assert content.startswith("---\n")
    head, body = content[4:].split("\n---\n", 1)
    fields = {}
    for line in head.splitlines():
        key, value = line.split(": ", 1)
        fields[key] = json.loads(value)
    return fields, body


async def log(client: AsyncClient, metric_id: str, **fields: Any) -> dict[str, Any]:
    body = {"id": new_id(), "kind": "metric_log", "metric_id": metric_id} | fields
    response = await client.post("/api/events", json=body)
    assert response.status_code == 201, response.text
    return dict(response.json())


async def seed(client: AsyncClient) -> dict[str, Any]:
    """A small but complete set of data: every metric type, tasks, captures."""
    area = await make_area(client, name="Health")
    sleep = await make_tracker(client, area["id"], name="Sleep")
    hours = await make_metric(client, sleep["id"], name="Hours", type="number", unit="h")
    quality = await make_metric(client, sleep["id"], name="Quality", type="scale")
    music = await make_area(client, name="Music")
    guitar = await make_tracker(client, music["id"], name="Guitar")
    practice = await make_metric(client, guitar["id"], name="Practice", type="duration")
    played = await make_metric(client, guitar["id"], name="Played", type="boolean")
    food = await make_metric(
        client, guitar["id"], name="Food", type="choice", options={"choices": ["rice", "roti"]}
    )
    note = await make_metric(client, guitar["id"], name="Note", type="text")

    day = datetime(2026, 10, 20, 7, 30, tzinfo=UTC)
    await log(client, hours["id"], ts=day.isoformat(), value_num=7.5)
    await log(client, hours["id"], ts=(day + timedelta(days=1)).isoformat(), value_num=8)
    await log(client, quality["id"], ts=day.isoformat(), value_num=4)
    await log(client, practice["id"], ts=day.isoformat(), value_num=1800)
    await log(client, played["id"], ts=day.isoformat(), value_num=1)
    await log(client, food["id"], ts=day.isoformat(), value_text="roti")
    await log(client, note["id"], ts=day.isoformat(), value_text="=felt great, “really”")
    gone = await log(client, hours["id"], ts=(day + timedelta(days=2)).isoformat(), value_num=6)
    async with get_engine().begin() as conn:  # a deleted log (tombstone) isn't exported
        await conn.execute(
            text("UPDATE events SET deleted_at = now() WHERE id = :id"), {"id": gone["id"]}
        )

    response = await client.post(
        "/api/events",
        json={
            "id": new_id(),
            "kind": "quick_log",
            "value_text": "Played for half an hour",
            "payload": {"tracker_id": guitar["id"]},
        },
    )
    assert response.status_code == 201, response.text

    task = {"id": new_id(), "title": "Read the magnetic sail paper", "due_date": "2026-10-20"}
    assert (await client.post("/api/tasks", json=task)).status_code == 201
    scales = {
        "id": new_id(),
        "title": "Practice scales 20 min",
        "area_id": music["id"],
        "starts_on": "2026-10-19",
        "rrule": "FREQ=WEEKLY;BYDAY=MO,WE,FR",
    }
    assert (await client.post("/api/tasks", json=scales)).status_code == 201
    done = {"id": new_id(), "occurrence_date": "2026-10-21"}
    response = await client.post(f"/api/tasks/{scales['id']}/complete", json=done)
    assert response.status_code == 201, response.text

    idea = {
        "id": new_id(),
        "type": "idea",
        "body": "Could a magnetic sail use the solar wind for station-keeping at L1?\n\nMore.",
    }
    assert (await client.post("/api/nodes", json=idea)).status_code == 201
    link = {
        "id": new_id(),
        "type": "source",
        "title": "Magnetic sails: a review",
        "source_url": "https://arxiv.org/abs/2601.01234",
    }
    assert (await client.post("/api/nodes", json=link)).status_code == 201
    return {"hours": hours, "practice": practice, "idea": idea, "link": link, "scales": scales}


# --- The export end to end --------------------------------------------------------------


async def test_export_writes_every_file(
    auth_client: AsyncClient, export_dir: Path, fake_dump: list[Path]
) -> None:
    rows = await seed(auth_client)

    response = await auth_client.post("/api/export")

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["trigger"] == "manual"
    assert result["folder"] == str(export_dir)
    assert result["counts"] == {
        "areas": 2,
        "trackers": 2,
        "metrics": 6,
        "metric_logs": 7,
        "quick_logs": 1,
        "tasks": 2,
        "task_completions": 1,
        "nodes": 2,
        "attachments": 0,
    }
    assert result["dump_error"] is None
    assert result["dump_file"] == f"db/{fake_dump[0].name}"
    assert result["dump_bytes"] == 10

    # Metrics: one CSV each, values in the units people use, the deleted log left out.
    hours = read_csv(export_dir / "metrics" / "Health - Sleep - Hours.csv")
    assert [(r["value"], r["unit"]) for r in hours] == [("7.5", "h"), ("8", "h")]
    first = datetime(2026, 10, 20, 7, 30, tzinfo=UTC).astimezone()
    assert hours[0]["date"] == first.date().isoformat()
    assert hours[0]["time"] == first.strftime("%H:%M")
    assert hours[0]["timestamp_utc"] == "2026-10-20T07:30:00Z"
    practice = read_csv(export_dir / "metrics" / "Music - Guitar - Practice.csv")
    assert [(r["value"], r["unit"]) for r in practice] == [("30", "min")]
    assert read_csv(export_dir / "metrics" / "Music - Guitar - Played.csv")[0]["value"] == "yes"
    assert read_csv(export_dir / "metrics" / "Health - Sleep - Quality.csv")[0]["unit"] == "of 5"
    assert read_csv(export_dir / "metrics" / "Music - Guitar - Food.csv")[0]["value"] == "roti"
    # Text that a spreadsheet would run as a formula is kept as text.
    note = read_csv(export_dir / "metrics" / "Music - Guitar - Note.csv")
    assert note[0]["value"] == "'=felt great, “really”"

    quick = read_csv(export_dir / "quick-logs.csv")
    assert [(r["text"], r["tracker"]) for r in quick] == [("Played for half an hour", "Guitar")]

    tasks = read_csv(export_dir / "tasks.csv")
    assert {t["title"]: t["repeats"] for t in tasks} == {
        "Read the magnetic sail paper": "",
        "Practice scales 20 min": "FREQ=WEEKLY;BYDAY=MO,WE,FR",
    }
    completions = read_csv(export_dir / "task-completions.csv")
    assert [(c["task"], c["occurrence_date"]) for c in completions] == [
        ("Practice scales 20 min", "2026-10-21")
    ]
    fields, body = front_matter(export_dir / "tasks" / "Practice scales 20 min.md")
    assert fields["area"] == "Music"
    assert fields["repeats"] == "FREQ=WEEKLY;BYDAY=MO,WE,FR"
    assert fields["done_on"] == ["2026-10-21"]
    assert body.strip() == "# Practice scales 20 min"

    title = "Could a magnetic sail use the solar wind for station-keeping at L1"
    fields, body = front_matter(export_dir / "brain" / f"{title}.md")  # "?" isn't allowed
    assert fields["id"] == rows["idea"]["id"]
    assert fields["type"] == "idea"
    assert fields["metadata"] == {"processed": False}
    assert body.strip() == rows["idea"]["body"]
    fields, _ = front_matter(export_dir / "brain" / "Magnetic sails a review.md")
    assert fields["source_url"] == "https://arxiv.org/abs/2601.01234"
    assert fields["metadata"]["kind"] == "paper"

    structure = json.loads((export_dir / "trackers.json").read_text(encoding="utf-8"))
    assert [a["name"] for a in structure["areas"]] == ["Health", "Music"]
    sleep = structure["areas"][0]["trackers"][0]
    assert sleep["name"] == "Sleep"
    assert [(m["name"], m["type"], m["csv"]) for m in sleep["metrics"]] == [
        ("Hours", "number", "metrics/Health - Sleep - Hours.csv"),
        ("Quality", "scale", "metrics/Health - Sleep - Quality.csv"),
    ]

    # Settings reads the same result back.
    status = (await auth_client.get("/api/export")).json()
    assert status["folder"] == str(export_dir)
    assert status["last"] == result


async def test_a_second_export_replaces_the_files_and_keeps_other_things(
    auth_client: AsyncClient, export_dir: Path, fake_dump: list[Path]
) -> None:
    rows = await seed(auth_client)
    await auth_client.post("/api/export")
    (export_dir / ".git").mkdir()
    (export_dir / "my notes.txt").write_text("mine", encoding="utf-8")

    response = await auth_client.delete(f"/api/nodes/{rows['link']['id']}")
    assert response.status_code in (200, 204), response.text
    assert (await auth_client.post("/api/export")).status_code == 200

    assert not (export_dir / "brain" / "Magnetic sails a review.md").exists()
    assert len(list((export_dir / "brain").iterdir())) == 1
    assert (export_dir / ".git").is_dir()
    assert (export_dir / "my notes.txt").read_text(encoding="utf-8") == "mine"
    assert not (export_dir / service.STAGING).exists()


async def test_a_failed_backup_still_writes_the_files(
    auth_client: AsyncClient, export_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(_dest: Path, _target: DumpTarget) -> int:
        raise DumpError("Docker isn’t running, so the database couldn’t be backed up.")

    monkeypatch.setattr(service, "pg_dump", broken)
    await seed(auth_client)

    response = await auth_client.post("/api/export")

    assert response.status_code == 200
    result = response.json()
    assert result["dump_file"] is None
    assert result["dump_error"] == "Docker isn’t running, so the database couldn’t be backed up."
    assert (export_dir / "trackers.json").exists()
    assert (await auth_client.get("/api/export")).json()["last"]["dump_error"] is not None


async def test_an_empty_database_exports_empty_files(
    auth_client: AsyncClient, export_dir: Path, fake_dump: list[Path]
) -> None:
    response = await auth_client.post("/api/export")

    assert response.status_code == 200
    assert read_csv(export_dir / "tasks.csv") == []
    assert (export_dir / "brain").is_dir()
    assert json.loads((export_dir / "trackers.json").read_text(encoding="utf-8"))["areas"] == []


async def test_export_needs_export_dir(
    auth_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("EXPORT_DIR", "")
    get_settings.cache_clear()
    try:
        response = await auth_client.post("/api/export")
        status = (await auth_client.get("/api/export")).json()
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()

    assert response.status_code == 409
    assert "EXPORT_DIR" in response.json()["detail"]
    assert status == {"folder": None, "last": None}


async def test_export_needs_auth(client: AsyncClient) -> None:
    assert (await client.post("/api/export")).status_code == 401
    assert (await client.get("/api/export")).status_code == 401


# --- Rendering --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("title", "stem"),
    [
        ("Sleep: hours / night?", "Sleep hours night"),
        ("  trailing dots...  ", "trailing dots"),
        ("CON", "abcd1234"),
        ("???", "abcd1234"),
        ("x" * 200, "x" * 80),
    ],
)
def test_file_stems_are_safe_everywhere(title: str, stem: str) -> None:
    assert render.file_stem(title, fallback="abcd1234") == stem


def test_clashing_names_get_the_short_id() -> None:
    stems = render.StemAllocator()
    first, second = uuid.uuid4(), uuid.uuid4()

    assert stems.take("Idea", first) == "Idea"
    assert stems.take("idea", second) == f"idea ({str(second)[:8]})"


@pytest.mark.parametrize(
    ("value", "text"),
    [(7.5, "7.5"), (8.0, "8"), (-2.0, "-2"), (0.1 + 0.2, "0.3"), (1e7, "10000000")],
)
def test_numbers_read_plainly(value: float, text: str) -> None:
    assert render.number(value) == text


@pytest.mark.parametrize(
    ("value", "cell"),
    [("-3", "-3"), ("-tired", "'-tired"), ("@home", "'@home"), ("fine", "fine"), (None, "")],
)
def test_cells_never_become_formulas(value: str | None, cell: str) -> None:
    assert render.cell(value) == cell


def test_boolean_no_and_missing_values() -> None:
    metric = Metric(type="boolean", unit=None)
    assert render.metric_value(metric, Event(value_num=0)) == ("no", "")
    assert render.metric_value(Metric(type="number", unit=None), Event(value_num=None)) == ("", "")


# --- Schedule and dumps -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("last", "now", "due"),
    [
        (None, "2026-10-23T10:00", True),
        ("2026-10-23T03:05", "2026-10-23T10:00", False),  # done after 3 am today
        ("2026-10-23T02:55", "2026-10-23T10:00", True),  # last before 3 am: due
        ("2026-10-22T23:00", "2026-10-23T02:00", False),  # before 3 am: yesterday's counts
        ("2026-10-22T02:00", "2026-10-23T02:00", True),
    ],
)
def test_nightly_export_runs_once_after_3am(last: str | None, now: str, due: bool) -> None:
    tz = ZoneInfo("Europe/London")
    when = datetime.fromisoformat(now).replace(tzinfo=tz)
    previous = datetime.fromisoformat(last).replace(tzinfo=tz) if last else None
    assert is_due(previous, when) is due


def test_prune_keeps_the_newest_dumps(tmp_path: Path) -> None:
    start = datetime(2026, 10, 1, 3, 0)
    for day in range(5):
        (tmp_path / dump_name(start + timedelta(days=day))).write_bytes(b"x")
    (tmp_path / "keep-me.txt").write_bytes(b"x")

    removed = prune(tmp_path, keep=2)

    assert [p.name for p in removed] == [
        "spark-2026-10-01-0300.dump",
        "spark-2026-10-02-0300.dump",
        "spark-2026-10-03-0300.dump",
    ]
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "keep-me.txt",
        "spark-2026-10-04-0300.dump",
        "spark-2026-10-05-0300.dump",
    ]


def test_missing_docker_is_explained(tmp_path: Path) -> None:
    target = DumpTarget(
        database_url=get_settings().database_url,
        container="spark-db",
        docker="docker-that-does-not-exist",
    )
    with pytest.raises(DumpError, match="Couldn’t find Docker"):
        pg_dump(tmp_path / "x.dump", target)
    assert list(tmp_path.iterdir()) == []


def test_the_backup_leaves_the_google_sign_in_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D-108: no backup in EXPORT_DIR holds the token that can edit the owner's calendars."""
    seen: list[list[str]] = []

    def run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        seen.append(command)
        return subprocess.CompletedProcess(command, 0, b"", b"")

    monkeypatch.setattr(subprocess, "run", run)
    target = DumpTarget(database_url=get_settings().database_url, container="c", docker="docker")
    pg_dump(tmp_path / "x.dump", target)

    (command,) = seen
    at = command.index("--exclude-table-data")
    assert command[at + 1] == "google_auth"


# --- The real backup restores (P1-18 "done when") ---------------------------------------

CONTAINER = "spark-db"


def _container_running() -> bool:
    docker = shutil.which("docker")
    if docker is None:
        return False
    probe = subprocess.run(
        [docker, "exec", CONTAINER, "pg_dump", "--version"], capture_output=True, check=False
    )
    return probe.returncode == 0


def pg_restore(docker: str, dump: Path, user: str, database: str) -> CompletedProcess[bytes]:
    """Restore `dump` into `database` the way docs/BACKUP.md says to."""
    command = [
        docker,
        "exec",
        "-i",
        CONTAINER,
        "pg_restore",
        "--username",
        user,
        "--dbname",
        database,
    ]
    with dump.open("rb") as f:
        return subprocess.run(
            [*command, "--exit-on-error"], stdin=f, capture_output=True, check=False
        )


@pytest.mark.skipif(not _container_running(), reason="needs the spark-db container (just db)")
async def test_the_dump_restores_into_a_fresh_database(
    auth_client: AsyncClient, tmp_path: Path
) -> None:
    await seed(auth_client)
    url = make_url(get_settings().database_url)
    docker = shutil.which("docker")
    assert docker is not None
    dump = tmp_path / "spark.dump"

    size = await asyncio.to_thread(
        pg_dump, dump, DumpTarget(get_settings().database_url, CONTAINER, docker)
    )
    assert size > 0

    fresh = f"{url.database}_restore"
    admin = create_async_engine(url, isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        await conn.execute(text(f'DROP DATABASE IF EXISTS "{fresh}" WITH (FORCE)'))
        await conn.execute(text(f'CREATE DATABASE "{fresh}"'))
    try:
        restore = await asyncio.to_thread(pg_restore, docker, dump, url.username or "", fresh)
        assert restore.returncode == 0, restore.stderr.decode()

        tables = ["areas", "trackers", "metrics", "events", "tasks", "nodes", "settings"]
        counts_query = " UNION ALL ".join(
            f"SELECT '{t}', count(*), max(server_seq) FROM {t}"
            if t != "settings"
            else "SELECT 'settings', count(*), 0 FROM settings"
            for t in tables
        )
        restored = create_async_engine(url.set(database=fresh))
        async with get_engine().connect() as conn:
            before = (await conn.execute(text(counts_query))).all()
            seq_before = (await conn.execute(text("SELECT last_value FROM server_seq"))).scalar()
        async with restored.connect() as conn:
            after = (await conn.execute(text(counts_query))).all()
            seq_after = (await conn.execute(text("SELECT last_value FROM server_seq"))).scalar()
            heads = (await conn.execute(text("SELECT version_num FROM alembic_version"))).all()
        await restored.dispose()

        assert after == before
        assert seq_after == seq_before  # the pull cursor carries on where it was
        assert len(heads) == 1
    finally:
        async with admin.connect() as conn:
            await conn.execute(text(f'DROP DATABASE IF EXISTS "{fresh}" WITH (FORCE)'))
        await admin.dispose()
