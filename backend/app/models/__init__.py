"""All models, imported here so Base.metadata is complete for Alembic."""

from app.models.base import SERVER_SEQ_SEQUENCE, Base, SyncableMixin
from app.models.calendar import CalendarEvent, CalendarSync, GoogleAuth
from app.models.events import Event
from app.models.graph import Edge, LinkSuggestion, Node
from app.models.ingest import Attachment, Chunk, Extract
from app.models.jobs import Job, RadarQuery
from app.models.settings import Setting
from app.models.sync import SyncConflict
from app.models.tasks import Task
from app.models.tracking import Area, Metric, Tracker

SYNCABLE_MODELS: tuple[type[SyncableMixin], ...] = (
    Area, Tracker, Metric, Task, Event, Node, Edge, Attachment, CalendarEvent,
)  # fmt: skip

__all__ = [
    "SERVER_SEQ_SEQUENCE",
    "SYNCABLE_MODELS",
    "Area",
    "Attachment",
    "Base",
    "CalendarEvent",
    "CalendarSync",
    "Chunk",
    "Edge",
    "Event",
    "Extract",
    "GoogleAuth",
    "Job",
    "LinkSuggestion",
    "Metric",
    "Node",
    "RadarQuery",
    "Setting",
    "SyncConflict",
    "SyncableMixin",
    "Task",
    "Tracker",
]
