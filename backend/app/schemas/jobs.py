"""API schemas for the AI status and the job list (P2-05)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

JobStatus = Literal["queued", "running", "done", "failed", "parked"]


class JobProgress(BaseModel):
    """How far a job has got through a PDF: "Reading page 120 of 400" (P2-09)."""

    page: int
    pages: int


class CurrentJob(BaseModel):
    kind: str
    started_at: datetime | None
    progress: JobProgress | None = None


class LlmStatusOut(BaseModel):
    ollama_reachable: bool
    worker_running: bool
    available: bool  # LLM work can run now: the worker runs and Ollama answers
    working: int  # jobs that can run now, queued or running
    paused: int  # jobs that wait for the worker or Ollama
    current_job: CurrentJob | None
    parked: int  # jobs that need a look


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    status: str
    priority: int
    attempts: int
    error: str | None
    prompt_name: str | None
    prompt_version: str | None
    model: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
