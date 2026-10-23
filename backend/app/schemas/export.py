from datetime import datetime
from typing import Literal

from pydantic import BaseModel

ExportTrigger = Literal["manual", "nightly"]


class ExportCounts(BaseModel):
    areas: int
    trackers: int
    metrics: int
    metric_logs: int
    quick_logs: int
    tasks: int
    task_completions: int
    nodes: int
    attachments: int = 0  # files in EXPORT_DIR/attachments (P2-09)


class ExportOut(BaseModel):
    """One finished export. The files are always written; the database backup can fail on
    its own (Docker not running), and then `dump_error` says why."""

    exported_at: datetime
    trigger: ExportTrigger
    folder: str
    counts: ExportCounts
    dump_file: str | None
    dump_bytes: int | None
    dump_error: str | None


class ExportStatus(BaseModel):
    """Where exports go (null when EXPORT_DIR isn't set) and the last one, if any."""

    folder: str | None
    last: ExportOut | None
