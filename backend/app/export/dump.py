"""The database backup: `pg_dump` run inside the Postgres container (P1-18).

Running it in the container means nothing extra is installed on Windows and pg_dump always
matches the server's version. The dump is Postgres's compressed custom format; restore it
with `pg_restore` (docs/BACKUP.md).
"""

import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy import make_url

DUMP_TIMEOUT_SECONDS = 600
DUMPS_TO_KEEP = 30


@dataclass(frozen=True)
class DumpTarget:
    """Which database to dump, and how to reach the container it runs in."""

    database_url: str
    container: str
    docker: str


class DumpError(Exception):
    """pg_dump didn't produce a backup; the message says why, in plain words."""


def dump_name(when: datetime) -> str:
    return f"spark-{when.strftime('%Y-%m-%d-%H%M')}.dump"


def pg_dump(dest: Path, target: DumpTarget) -> int:
    """Write a custom-format dump of the app's database to `dest`; returns its size.

    Blocking (a subprocess): call it from a thread. The dump goes to a `.partial` file
    first, so `dest` only ever holds a complete backup.
    """
    url = make_url(target.database_url)
    container, docker = target.container, target.docker
    command = [
        docker, "exec", container,
        "pg_dump", "--username", url.username or "postgres", "--dbname", url.database or "",
        "--format", "custom",
        # The Google sign-in never goes into a backup (D-108); a restore asks for Connect.
        "--exclude-table-data", "google_auth",
    ]  # fmt: skip
    partial = dest.with_name(dest.name + ".partial")
    try:
        with partial.open("wb") as out:
            result = subprocess.run(
                command,
                stdout=out,
                stderr=subprocess.PIPE,
                timeout=DUMP_TIMEOUT_SECONDS,
                check=False,
            )
    except FileNotFoundError as exc:
        partial.unlink(missing_ok=True)
        raise DumpError(f"Couldn’t find Docker (“{docker}”) on this laptop.") from exc
    except subprocess.TimeoutExpired as exc:
        partial.unlink(missing_ok=True)
        raise DumpError("pg_dump took longer than 10 minutes and was stopped.") from exc

    if result.returncode != 0:
        partial.unlink(missing_ok=True)
        raise DumpError(_reason(result.stderr.decode("utf-8", "replace"), container))
    size = partial.stat().st_size
    partial.replace(dest)
    return size


def _reason(stderr: str, container: str) -> str:
    text = stderr.strip()
    lowered = text.lower()
    if "no such container" in lowered:
        return f"The database container “{container}” isn’t there. Is `just db` running?"
    if "docker daemon" in lowered or "error during connect" in lowered:
        return "Docker isn’t running, so the database couldn’t be backed up."
    last = text.splitlines()[-1] if text else "pg_dump failed."
    return last[:300]


def prune(folder: Path, keep: int = DUMPS_TO_KEEP) -> list[Path]:
    """Delete all but the newest `keep` dumps (names sort by time); returns the removed."""
    dumps = sorted(folder.glob("spark-*.dump"))
    removed = dumps[:-keep] if keep > 0 else dumps
    for path in removed:
        path.unlink(missing_ok=True)
    return removed
