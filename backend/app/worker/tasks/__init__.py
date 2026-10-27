"""Job handlers, one module per task. Importing this package registers them all."""

from app.worker.tasks import (
    chat_notes,
    chunk_node,
    companion_note,
    distill_journal,
    embed_node,
    ingest_node,
    link_suggest,
    llm_check,
    map_quick_log,
    radar_fetch,
    radar_match,
    research_form,
    search,
    sketch_trackers,
    summarise_node,
    think_question,
)

__all__ = [
    "chat_notes",
    "chunk_node",
    "companion_note",
    "distill_journal",
    "embed_node",
    "ingest_node",
    "link_suggest",
    "llm_check",
    "map_quick_log",
    "radar_fetch",
    "radar_match",
    "research_form",
    "search",
    "sketch_trackers",
    "summarise_node",
    "think_question",
]
