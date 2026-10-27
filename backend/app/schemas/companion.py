"""API schemas for Today's companion note (P2-23, D-089)."""

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel


class NoteIn(BaseModel):
    day: date  # the device's day (YYYY-MM-DD)


class NoteOut(BaseModel):
    """`done`: the note is `text`. `queued`: being written (`text` is the day's last one, if
    any). `none`: nothing to say yet, so the device keeps its canned line."""

    status: Literal["done", "queued", "none"]
    text: str | None = None
    job_id: uuid.UUID | None = None
