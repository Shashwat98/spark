"""Reading journal files for import (P2-18, D-084). Pure: no database, no network.

One file is one entry.

- **Readers:** a file's text comes from the reader for its extension: text and Markdown
  today. A handwriting reader (OCR for pages written on an iPad) would be one more entry
  in `READERS` that returns text; dating, titles and the import don't change.
- **Its date** comes from, in order: the file name (`2024-03-14…`, optionally with a time,
  `2024-03-14 21-40`), a leading line that is a date (`# 14 March 2024`, or `14/03/2024,
  21:40`; it's dropped from the text), or the file's modified time. Day before month when
  it's ambiguous. Without a time the entry is set at noon, so it sorts on its day.
- **Its title:** "14 Mar 2024", or "Evening, 14 Mar 2024" when the time is known.
- **Its id** is derived from the file name and the date, so importing the file again
  finds the same entry instead of adding a duplicate.
"""

import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, tzinfo
from pathlib import PurePosixPath, PureWindowsPath
from typing import Literal

from dateutil import parser as dateparser
from dateutil.tz import tzlocal

# Ids of imported entries: uuid5(file name / date).
IMPORT_NAMESPACE = uuid.UUID("5d1f3a62-8c0e-4b7d-a2f9-6e4c1b8d0a37")
MAX_IMPORT_BYTES = 2 * 1024 * 1024  # a journal file is text; this is plenty

DatedBy = Literal["file_name", "heading", "modified"]
Reader = Callable[[bytes], str]


def read_text(data: bytes) -> str:
    """UTF-8 (with or without a BOM), else Windows' own encoding; newlines made plain."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


# TODO(phase-N): ".png", ".jpg", ".heic" and ".pdf" pages through a handwriting (OCR)
# reader, for journals written by hand on an iPad.
READERS: dict[str, Reader] = {".md": read_text, ".markdown": read_text, ".txt": read_text}


def base_name(filename: str) -> str:
    """The file's own name, without any folders (a browser sends only that anyway)."""
    return PureWindowsPath(PurePosixPath(filename).name).name.strip()


def reader_for(filename: str) -> Reader | None:
    return READERS.get(PurePosixPath(base_name(filename).lower()).suffix)


@dataclass(frozen=True)
class JournalFile:
    filename: str
    written_at: datetime  # timezone-aware
    has_time: bool
    dated_by: DatedBy
    body: str

    @property
    def entry_id(self) -> uuid.UUID:
        return entry_id(self.filename, self.written_at.date())

    @property
    def title(self) -> str:
        return entry_title(self.written_at, has_time=self.has_time)


def entry_id(filename: str, day: date) -> uuid.UUID:
    return uuid.uuid5(IMPORT_NAMESPACE, f"{base_name(filename).casefold()}/{day.isoformat()}")


def part_of_day(hour: int) -> str:
    """The same boundaries as a new entry's title on the device (D-083)."""
    if 5 <= hour < 12:
        return "Morning"
    if 12 <= hour < 17:
        return "Afternoon"
    if 17 <= hour < 22:
        return "Evening"
    return "Night"


def entry_title(written_at: datetime, *, has_time: bool) -> str:
    day = f"{written_at.day} {written_at:%b %Y}"
    return f"{part_of_day(written_at.hour)}, {day}" if has_time else day


_FILE_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[ T_.-]+(\d{1,2})[-:.h](\d{2})(?!\d))?(?!\d)")
_YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
NOON = time(12)


def date_from_name(filename: str) -> tuple[date, time | None] | None:
    match = _FILE_DATE.match(base_name(filename))
    if not match:
        return None
    year, month, day, hour, minute = match.groups()
    try:
        found = date(int(year), int(month), int(day))
        clock = time(int(hour), int(minute)) if hour is not None else None
    except ValueError:
        return None
    return found, clock


def date_from_line(line: str) -> tuple[date, time | None] | None:
    """A line that is only a date (and maybe a time), with its year written out."""
    text = line.strip().lstrip("#").strip()
    if not text or len(text) > 60 or not _YEAR.search(text):
        return None
    # Parsed twice with different defaults: what the line doesn't say comes out different.
    a_default, b_default = datetime(2000, 1, 1, 0, 0), datetime(2001, 2, 2, 1, 1)
    try:
        a = dateparser.parse(text, default=a_default, dayfirst=True)
        b = dateparser.parse(text, default=b_default, dayfirst=True)
    except (ValueError, OverflowError):
        return None
    if (a.year, a.month, a.day) != (b.year, b.month, b.day):
        return None  # a month or a year alone isn't a day
    clock = time(a.hour, a.minute) if (a.hour, a.minute) == (b.hour, b.minute) else None
    return a.date(), clock


def _leading_date(text: str) -> tuple[tuple[date, time | None], str] | None:
    """The first line's date and the text without that line."""
    lines = text.split("\n")
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first is None:
        return None
    found = date_from_line(lines[first])
    if found is None:
        return None
    return found, "\n".join(lines[first + 1 :])


def parse_entry(
    filename: str, text: str, modified: datetime | None, tz: tzinfo | None = None
) -> JournalFile | None:
    """The entry a file holds, or None when nothing gives it a date."""
    tz = tz or tzlocal()
    body = text
    dated_by: DatedBy
    leading = _leading_date(text)
    from_name = date_from_name(filename)
    if from_name is not None:
        day, clock = from_name
        dated_by = "file_name"
        if leading is not None and leading[0][0] == day:
            # "# 14 March 2024, 21:40" atop 2024-03-14.md: the heading only repeats the date.
            clock = clock or leading[0][1]
            body = leading[1]
    elif leading is not None:
        (day, clock), body = leading
        dated_by = "heading"
    elif modified is not None:
        day, clock = modified.astimezone(tz).date(), None
        dated_by = "modified"
    else:
        return None
    written_at = datetime.combine(day, clock or NOON, tzinfo=tz)
    return JournalFile(
        filename=base_name(filename),
        written_at=written_at,
        has_time=clock is not None,
        dated_by=dated_by,
        body=body.strip(),
    )
