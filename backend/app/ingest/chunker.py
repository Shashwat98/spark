"""The structure-aware chunker (ARCHITECTURE §6, P2-08, D-074). Pure: text in, chunks out.

1. **Split** by structure: Markdown headings make sections (each chunk remembers its
   heading path), blank lines make paragraphs, and a paragraph too long for one chunk is
   split into sentences. Fenced code stays in one piece. Pages (PDFs, P2-09) are given as
   separate segments and each piece remembers its page.
2. **Pack** the pieces into chunks of about 600 tokens (400 to 800). A chunk never ends
   mid-sentence. A new section starts a new chunk once the current one has at least 400
   tokens; smaller sections join the next.
3. **Overlap** about 12%: a chunk starts with the last whole sentences of the one before,
   within the same section, so an idea split across a boundary is still found whole.
4. **Short inputs stay whole:** anything up to 800 tokens is one chunk.

The only exception to "never mid-sentence" is a single sentence longer than 800 tokens
(a table or a run-on line), which is cut at word boundaries; a code block that long is
cut between lines.

Tokens are estimated at 4 characters each (no tokenizer, D-062).
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

CHARS_PER_TOKEN = 4
TARGET_TOKENS = 600
MIN_TOKENS = 400
MAX_TOKENS = 800
OVERLAP_TOKENS = 72  # ~12% of the target
MAX_OVERLAP_TOKENS = 120  # never more than ~20%

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_FENCE = re.compile(r"^(```|~~~)")
# A sentence ends at . ! or ? (and any closing quotes or brackets), then space and a
# capital, digit, quote or opening bracket. Common abbreviations and initials don't end one.
_SENTENCE_END = re.compile(r"(?<=[.!?])[\"'”’)\]]*\s+(?=[\"'“‘(\[A-Z0-9])")
_ABBREVIATIONS = re.compile(
    r"(?:\b(?:e\.g|i\.e|etc|vs|al|cf|Fig|fig|Eq|eq|Dr|Mr|Mrs|Ms|Prof|St|No|approx|ca)"
    r"|\b[A-Z])\.$"
)


def estimate_tokens(text: str) -> int:
    return max(1, (len(text) + CHARS_PER_TOKEN - 1) // CHARS_PER_TOKEN)


@dataclass(frozen=True)
class Piece:
    """A sentence, a short paragraph or a code block, with where it came from."""

    text: str
    heading_path: tuple[str, ...]
    page: int | None
    paragraph_start: bool  # first piece of its paragraph (joined with a blank line)
    is_sentence: bool  # can be carried into the next chunk as overlap

    @property
    def tokens(self) -> int:
        return estimate_tokens(self.text)


@dataclass
class ChunkOut:
    seq: int
    text: str
    token_count: int
    locator: dict[str, Any] | None
    heading_path: tuple[str, ...] = field(default=())


# ---------------------------------------------------------------- splitting


def split_sentences(paragraph: str) -> list[str]:
    """Sentences of a paragraph, keeping abbreviations and initials together."""
    parts: list[str] = []
    start = 0
    for match in _SENTENCE_END.finditer(paragraph):
        candidate = paragraph[start : match.start()].rstrip()
        if _ABBREVIATIONS.search(candidate) or not candidate:
            continue
        parts.append(candidate)
        start = match.end()
    tail = paragraph[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def _cut_code(block: str) -> list[str]:
    """A code block over the maximum, cut between lines."""
    limit = MAX_TOKENS * CHARS_PER_TOKEN
    pieces, current = [], ""
    for line in block.split("\n"):
        if current and len(current) + 1 + len(line) > limit:
            pieces.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current:
        pieces.append(current)
    return pieces


def _cut_long(sentence: str) -> list[str]:
    """A sentence over the maximum, cut at word boundaries (the only mid-sentence cut)."""
    limit = MAX_TOKENS * CHARS_PER_TOKEN
    pieces, current = [], ""
    for word in sentence.split(" "):
        if current and len(current) + 1 + len(word) > limit:
            pieces.append(current)
            current = word
        else:
            current = f"{current} {word}" if current else word
    if current:
        pieces.append(current)
    return pieces


def _paragraphs(text: str) -> Iterable[tuple[tuple[str, ...], str, bool]]:
    """(heading path, paragraph, is code) in order. Headings start sections."""
    path: list[tuple[int, str]] = []
    buffer: list[str] = []
    in_fence: str | None = None

    def flush() -> Iterable[tuple[tuple[str, ...], str, bool]]:
        block = "\n".join(buffer).strip()
        buffer.clear()
        if block:
            yield tuple(t for _, t in path), block, False

    for line in text.splitlines():
        if in_fence:
            buffer.append(line)
            if line.strip().startswith(in_fence):
                yield tuple(t for _, t in path), "\n".join(buffer).strip(), True
                buffer.clear()
                in_fence = None
            continue
        fence = _FENCE.match(line.strip())
        if fence:
            yield from flush()
            in_fence = fence.group(1)
            buffer.append(line)
            continue
        heading = _HEADING.match(line)
        if heading:
            yield from flush()
            level = len(heading.group(1))
            path = [(lvl, t) for lvl, t in path if lvl < level] + [(level, heading.group(2))]
            yield tuple(t for _, t in path), line.strip(), False
            continue
        if not line.strip():
            yield from flush()
        else:
            buffer.append(line.rstrip())
    if in_fence and buffer:  # an unclosed fence: keep what's there
        yield tuple(t for _, t in path), "\n".join(buffer).strip(), True
    else:
        yield from flush()


def pieces_of(text: str, page: int | None = None) -> list[Piece]:
    pieces: list[Piece] = []
    for path, paragraph, is_code in _paragraphs(text):
        if is_code:
            for i, part in enumerate(_cut_code(paragraph)):
                pieces.append(Piece(part, path, page, i == 0, False))
            continue
        if estimate_tokens(paragraph) <= MAX_TOKENS // 2:
            pieces.append(Piece(paragraph, path, page, True, True))
            continue
        sentences = [s for sentence in split_sentences(paragraph) for s in _cut_long(sentence)]
        for i, sentence in enumerate(sentences):
            pieces.append(Piece(sentence, path, page, i == 0, True))
    return pieces


# ---------------------------------------------------------------- packing


def _join(pieces: Sequence[Piece]) -> str:
    out = ""
    for piece in pieces:
        if not out:
            out = piece.text
        elif piece.paragraph_start:
            out += "\n\n" + piece.text
        else:
            out += " " + piece.text
    return out


def _locator(pieces: Sequence[Piece]) -> dict[str, Any] | None:
    locator: dict[str, Any] = {}
    pages = sorted({p.page for p in pieces if p.page is not None})
    if len(pages) == 1:
        locator["page"] = pages[0]
    elif pages:
        locator["pages"] = [pages[0], pages[-1]]
    path = next((p.heading_path for p in pieces if p.heading_path), ())
    if path:
        locator["heading_path"] = list(path)
    return locator or None


def _overlap(previous: Sequence[Piece]) -> list[Piece]:
    """The last whole sentences of a chunk, about 12% of a target chunk, same section."""
    if not previous:
        return []
    section = previous[-1].heading_path
    carried: list[Piece] = []
    tokens = 0
    for piece in reversed(previous):
        if not piece.is_sentence or piece.heading_path != section:
            break
        if tokens + piece.tokens > MAX_OVERLAP_TOKENS:
            break
        carried.insert(0, piece)
        tokens += piece.tokens
        if tokens >= OVERLAP_TOKENS:
            break
    if len(carried) == len(previous):
        return []  # the whole chunk would repeat
    if carried:  # it reads as the start of a paragraph in the new chunk
        first = carried[0]
        carried[0] = Piece(first.text, first.heading_path, first.page, True, True)
    return carried


def chunk(segments: str | Sequence[tuple[int | None, str]]) -> list[ChunkOut]:
    """Chunks of a text, or of pages given as (page number, text); None is no page."""
    pieces = (
        pieces_of(segments)
        if isinstance(segments, str)
        else [p for page, text in segments for p in pieces_of(text, page)]
    )
    if not pieces:
        return []
    total = sum(p.tokens for p in pieces)
    if total <= MAX_TOKENS:  # short inputs stay whole
        return [_make(0, pieces)]

    chunks: list[list[Piece]] = []
    current: list[Piece] = []
    carried = 0  # how many pieces at the start of `current` are overlap
    for piece in pieces:
        size = sum(p.tokens for p in current)
        new_section = bool(current) and piece.heading_path != current[-1].heading_path
        full = size + piece.tokens > MAX_TOKENS or size >= TARGET_TOKENS
        if len(current) > carried and (full or (new_section and size >= MIN_TOKENS)):
            chunks.append(current)
            current = [] if new_section else _overlap(current)
            carried = len(current)
        current.append(piece)
    fresh = current[carried:]
    if fresh:
        tail = sum(p.tokens for p in current)
        if chunks and tail < MIN_TOKENS and sum(p.tokens for p in chunks[-1] + fresh) <= MAX_TOKENS:
            chunks[-1] = chunks[-1] + fresh  # a small tail joins the chunk before
        else:
            chunks.append(current)
    return [_make(i, c) for i, c in enumerate(chunks)]


def _make(seq: int, pieces: Sequence[Piece]) -> ChunkOut:
    text = _join(pieces)
    path = next((p.heading_path for p in pieces if p.heading_path), ())
    return ChunkOut(seq, text, estimate_tokens(text), _locator(pieces), path)
