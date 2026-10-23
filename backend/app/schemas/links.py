"""API schemas for link previews (P2-07; `pdf` P2-09)."""

from pydantic import BaseModel


class LinkPreviewOut(BaseModel):
    url: str
    kind: str  # web, paper, video, pdf: read from the address (D-043)
    found: bool  # false: nothing could be read; show the raw address
    title: str | None = None
    site: str | None = None  # "arXiv", "YouTube", the site's name or its domain
    year: int | None = None
    authors: list[str] = []
    # A PDF can be saved: an arXiv paper, or an address that is (or serves) a PDF. The sheet
    # shows "Also save the PDF" then (SCREENS §3.3, P2-09).
    pdf: bool = False
