"""API schemas for the research radar (P2-13, SCREENS §5.1, D-079)."""

from typing import Literal

from pydantic import BaseModel


class RadarStatusOut(BaseModel):
    last_run_at: str | None  # ISO time the last run finished
    trigger: Literal["nightly", "manual"] | None  # what started it
    papers_new: int | None  # new papers that run found
    queries: int | None  # queries it searched
    semantic_scholar: str | None  # ok, or rate_limited (left out for the rest of that run)
    new_matches: int  # matches still new from the last run
    running: bool  # a run or its matching is queued or under way
    has_queries: bool  # some idea has a research form with queries


class MatchOut(BaseModel):
    """A research match (SCREENS §5.1's Match): a suggested paper and the idea it suits."""

    id: str  # the edge
    paper_id: str
    title: str
    authors: list[str]
    year: int | None
    source: Literal["arxiv", "semantic_scholar"]
    url: str | None
    pdf_url: str | None
    idea_id: str
    idea_title: str
    reason: str
    found_at: str
    status: Literal["new", "kept", "dismissed"]
