"""Import a folder of journal files on the laptop (P2-18, D-084).

    just import-journal "<folder>"              # import
    just import-journal "<folder>" --dry-run    # only say what would happen

Every .md, .markdown and .txt file in the folder (and its subfolders) becomes one private
journal entry, the same way as importing from Settings (`services/journal_import.py`):
dated from its file name, its first line or its modified time; imported again, it's
updated rather than duplicated. Writes to the database in DATABASE_URL (the .env's, unless
set); the worker then chunks and embeds the entries.
"""

import argparse
import asyncio
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from sqlalchemy import make_url

from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.ingest.journal import READERS
from app.services.journal_import import import_file

DATED_BY = {"file_name": "its name", "heading": "its first line", "modified": "when it was saved"}


def journal_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in READERS)


async def run(folder: Path, dry_run: bool) -> int:
    files = journal_files(folder)
    database = make_url(get_settings().database_url).database
    print(
        f"{len(files)} journal files in {folder}, {'dry run on' if dry_run else 'into'} {database}"
    )
    counts: Counter[str] = Counter()
    for path in files:
        modified = datetime.fromtimestamp(path.stat().st_mtime, UTC)
        async with get_sessionmaker()() as session:
            result = await import_file(
                session, path.name, path.read_bytes(), modified, dry_run=dry_run
            )
            if dry_run:
                await session.rollback()
            else:
                await session.commit()
        counts[result.outcome] += 1
        where = path.relative_to(folder)
        if result.outcome == "skipped":
            print(f"  skipped    {where}: {result.reason}")
        else:
            by = DATED_BY[result.dated_by or "modified"]
            print(f"  {result.outcome:<10} {where} -> {result.title} (dated by {by})")
    await get_engine().dispose()
    summary = ", ".join(f"{n} {outcome}" for outcome, n in sorted(counts.items()))
    print(f"{'Would be' if dry_run else 'Done'}: {summary or 'nothing to import'}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--dry-run", action="store_true", help="say what would happen, write nothing"
    )
    args = parser.parse_args()
    folder = args.folder.expanduser().resolve()
    if not folder.is_dir():
        print(f"{folder} isn't a folder.", file=sys.stderr)
        return 2
    return asyncio.run(run(folder, args.dry_run))


if __name__ == "__main__":
    sys.exit(main())
