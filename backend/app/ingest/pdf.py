"""Reading a PDF's text, page by page (P2-09, ARCHITECTURE §6, D-075).

- pymupdf reads each page's text blocks in reading order. Each block's lines run
  together into one paragraph, and a word hyphenated across a line end is joined.
- Pages keep their numbers (from 1): the extract stores every page, empty ones too,
  separated by form feeds, and `pages_of` gives the chunker `(page, text)` back.
- A PDF with (almost) no text is scanned pages with no text layer: `NeedsOcr`. OCR is
  out of scope until it's needed (ARCHITECTURE §6).

Blocking: run it in a thread.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf

PAGE_BREAK = "\f"
# Fewer characters than this per page, on average, means scanned pages with no text layer.
MIN_CHARS_PER_PAGE = 20
_FLAGS = pymupdf.TEXT_MEDIABOX_CLIP  # text outside the page is left out
_HYPHENATED = re.compile(r"(?<=[a-z])-[ \t]*\n[ \t]*(?=[a-z])")


class PdfError(Exception):
    """The PDF can't be read; the message says why, for a person."""


class NotAPdf(PdfError):
    pass


class NeedsOcr(PdfError):
    pass


@dataclass(frozen=True)
class PdfText:
    pages: list[str]  # every page's text, in order; page n is pages[n - 1]
    title: str | None
    author: str | None

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def extract(self) -> str:
        """The text as stored in `extracts` (format 'pdf')."""
        return PAGE_BREAK.join(self.pages)


def pages_of(extract: str) -> list[tuple[int, str]]:
    """A stored PDF extract as (page number, text), leaving out empty pages."""
    return [(i, text) for i, text in enumerate(extract.split(PAGE_BREAK), start=1) if text.strip()]


def _page_text(page: pymupdf.Page) -> str:
    blocks = page.get_text("blocks", flags=_FLAGS, sort=True)
    # (x0, y0, x1, y1, text, block number, type): type 0 is text, 1 an image.
    paragraphs = (
        " ".join(_HYPHENATED.sub("", block[4]).split()) for block in blocks if block[6] == 0
    )
    return "\n\n".join(p for p in paragraphs if p).replace(PAGE_BREAK, " ")


def read_pdf(source: bytes | Path) -> PdfText:
    """Every page's text. Raises NotAPdf, or NeedsOcr for scanned pages."""
    try:
        doc = (
            pymupdf.open(stream=source, filetype="pdf")
            if isinstance(source, bytes)
            else pymupdf.open(source, filetype="pdf")
        )
    except Exception as exc:  # pymupdf raises several kinds for a broken file
        raise NotAPdf("Spark couldn't open it as a PDF; the file may be damaged.") from exc
    with doc:
        if doc.needs_pass:
            raise NotAPdf("The PDF is locked with a password, so Spark can't read it.")
        if doc.page_count == 0:
            raise NotAPdf("The PDF has no pages.")
        pages = [_page_text(page) for page in doc]
        meta = doc.metadata or {}
    chars = sum(len("".join(text.split())) for text in pages)
    if chars < MIN_CHARS_PER_PAGE * len(pages):
        raise NeedsOcr(
            "Needs OCR: this PDF is scanned pages with no text layer, and Spark can't read "
            "those yet."
        )
    return PdfText(
        pages=pages,
        title=(meta.get("title") or "").strip() or None,
        author=(meta.get("author") or "").strip() or None,
    )
