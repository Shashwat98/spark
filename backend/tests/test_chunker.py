"""The chunker (P2-08, ARCHITECTURE §6, D-074). A CLAUDE.md must-have: boundaries, overlap,
locators. Most tests check invariants that must hold for any input."""

import itertools
import re

import pytest

from app.ingest.chunker import (
    MAX_OVERLAP_TOKENS,
    MAX_TOKENS,
    MIN_TOKENS,
    ChunkOut,
    chunk,
    estimate_tokens,
    split_sentences,
)

TOPICS = ["ion thrusters", "solar sails", "Hall thrusters", "nuclear reactors", "radiators"]


def sentence(i: int) -> str:
    return f"Sentence {i} explains how {TOPICS[i % len(TOPICS)]} trade thrust for efficiency."


def paragraph(start: int, n: int = 6) -> str:
    return " ".join(sentence(i) for i in range(start, start + n))


def prose(paragraphs: int, per: int = 6, start: int = 0) -> str:
    return "\n\n".join(paragraph(start + p * per, per) for p in range(paragraphs))


def sentences_in(text: str) -> list[str]:
    return re.findall(r"Sentence \d+ [^.]*\.", text)


def check_invariants(chunks: list[ChunkOut], source: str) -> None:
    """Size, order, coverage, never mid-sentence, overlap only from the previous chunk."""
    assert [c.seq for c in chunks] == list(range(len(chunks)))
    for c in chunks:
        assert c.token_count <= MAX_TOKENS, c.token_count
        assert c.token_count == estimate_tokens(c.text)
    for c in chunks[:-1]:
        assert c.token_count >= MIN_TOKENS, c.token_count
    wanted = sentences_in(source)
    seen: list[str] = []
    for i, c in enumerate(chunks):
        mine = sentences_in(c.text)
        assert c.text.rstrip().endswith("."), f"chunk {i} ends mid-sentence: …{c.text[-40:]!r}"
        if i and seen:
            # Anything repeated is the overlap: the tail of the chunk before, in order.
            repeated = [s for s in mine if s in seen]
            assert mine[: len(repeated)] == repeated
            before = sentences_in(chunks[i - 1].text)
            assert repeated == before[len(before) - len(repeated) :]
            mine = mine[len(repeated) :]
        seen += mine
    assert seen == wanted  # every sentence once, in order (apart from the overlap)


# ---------------------------------------------------------------- whole and empty


def test_nothing_in_nothing_out() -> None:
    assert chunk("") == []
    assert chunk("   \n\n  ") == []


def test_short_inputs_stay_whole() -> None:
    text = "# Solar sails\n\nLight pushes on a mirror. Over months it adds up."

    [only] = chunk(text)

    assert only.text == text
    assert only.locator == {"heading_path": ["Solar sails"]}


def test_up_to_800_tokens_is_still_one_chunk() -> None:
    text = prose(1, per=40)
    assert estimate_tokens(text) <= MAX_TOKENS

    assert len(chunk(text)) == 1


# ---------------------------------------------------------------- boundaries


@pytest.mark.parametrize("paragraphs", [8, 15, 40])
def test_long_prose_obeys_every_rule(paragraphs: int) -> None:
    text = prose(paragraphs)

    chunks = chunk(text)

    assert len(chunks) > 1
    check_invariants(chunks, text)


def test_chunks_aim_for_about_600_tokens() -> None:
    chunks = chunk(prose(60))

    middle = [c.token_count for c in chunks[:-1]]
    assert 550 <= sum(middle) / len(middle) <= 760


def test_one_huge_paragraph_is_split_between_sentences() -> None:
    text = paragraph(0, n=150)  # one paragraph, ~2,700 tokens

    chunks = chunk(text)

    assert len(chunks) >= 4
    check_invariants(chunks, text)


def test_abbreviations_initials_and_decimals_dont_end_a_sentence() -> None:
    text = "Dr. Smith flew in 2024. The probe, e.g. a sail, went 3.5 km/s! J. R. Hall agreed. Fine."

    assert split_sentences(text) == [
        "Dr. Smith flew in 2024.",
        "The probe, e.g. a sail, went 3.5 km/s!",
        "J. R. Hall agreed.",
        "Fine.",
    ]


def test_a_sentence_too_long_for_any_chunk_is_cut_between_words() -> None:
    run_on = " ".join(f"word{i}" for i in range(2500))  # no full stop at all

    chunks = chunk(run_on)

    assert all(c.token_count <= MAX_TOKENS for c in chunks)
    assert " ".join(c.text for c in chunks).split() == run_on.split()


def test_code_blocks_stay_whole() -> None:
    code = "```python\n" + "\n".join(f"x{i} = {i}  # step" for i in range(40)) + "\n```"
    text = prose(4) + "\n\n" + code + "\n\n" + prose(4, start=100)

    chunks = chunk(text)

    holding = [c for c in chunks if "```python" in c.text]
    assert len(holding) == 1 and code in holding[0].text


def test_a_code_block_too_long_for_a_chunk_is_cut_between_lines() -> None:
    lines = [f"value_{i} = compute(step={i})  # a long enough line" for i in range(200)]
    code = "```\n" + "\n".join(lines) + "\n```"

    chunks = chunk(code)

    assert len(chunks) > 1 and all(c.token_count <= MAX_TOKENS for c in chunks)
    for line in lines:
        assert sum(line in c.text for c in chunks) == 1  # never cut inside a line


# ---------------------------------------------------------------- overlap


def test_overlap_is_about_12_percent_of_whole_sentences_from_the_chunk_before() -> None:
    chunks = chunk(prose(20))

    for before, after in itertools.pairwise(chunks):
        tail = sentences_in(before.text)
        head = sentences_in(after.text)
        shared = [s for s in head if s in tail]
        assert shared, "consecutive chunks in one section overlap"
        assert shared == tail[-len(shared) :]  # the end of the chunk before
        tokens = sum(estimate_tokens(s) for s in shared)
        assert 40 <= tokens <= MAX_OVERLAP_TOKENS
        assert after.text.startswith(shared[0])


def test_no_overlap_across_sections() -> None:
    text = "# One\n\n" + prose(6) + "\n\n# Two\n\n" + prose(6, start=500)

    chunks = chunk(text)

    first_two = next(i for i, c in enumerate(chunks) if c.text.startswith("# Two"))
    assert first_two > 0
    starts, before = chunks[first_two], chunks[first_two - 1]
    assert not set(sentences_in(starts.text)) & set(sentences_in(before.text))


# ---------------------------------------------------------------- locators


def test_heading_paths_follow_nesting() -> None:
    text = (
        "# Propulsion\n\n" + prose(5)
        + "\n\n## Ion drives\n\n" + prose(5, start=100)
        + "\n\n### Erosion\n\n" + prose(5, start=200)
        + "\n\n## Sails\n\n" + prose(5, start=300)
    )  # fmt: skip

    chunks = chunk(text)
    paths = [c.locator["heading_path"] for c in chunks if c.locator]

    assert ["Propulsion", "Ion drives", "Erosion"] in paths
    assert ["Propulsion", "Sails"] in paths  # a level-2 heading closes the level-3 one
    assert ["Propulsion", "Ion drives", "Sails"] not in paths
    check_invariants(chunks, text)


def test_a_new_section_starts_a_new_chunk_once_the_current_one_is_big_enough() -> None:
    text = "# One\n\n" + prose(4) + "\n\n# Two\n\n" + prose(4, start=500)

    chunks = chunk(text)

    assert any(c.text.startswith("# Two") for c in chunks)


def test_small_sections_join_the_next() -> None:
    notes = [f"## Note {i}\n\nA short thought about sails, number {i}." for i in range(80)]
    text = "\n\n".join(notes)

    chunks = chunk(text)

    assert len(chunks) < 80 / 3
    assert all(c.token_count <= MAX_TOKENS for c in chunks)


def test_pages_become_page_locators() -> None:
    pages = [(page, prose(3, start=page * 100)) for page in range(1, 7)]

    chunks = chunk(pages)

    locators = [c.locator for c in chunks]
    assert all(loc and ("page" in loc or "pages" in loc) for loc in locators)
    first, last = locators[0], locators[-1]
    assert first is not None and last is not None
    assert first.get("page", (first.get("pages") or [None])[0]) == 1
    assert last.get("page", (last.get("pages") or [0, 0])[1]) == 6
    spans = [loc["pages"] for loc in locators if loc and "pages" in loc]
    assert all(a < b for a, b in spans)


def test_a_short_document_of_one_page_keeps_its_page() -> None:
    assert chunk([(4, "Only a little here.")])[0].locator == {"page": 4}


# ---------------------------------------------------------------- stable


def test_the_same_text_always_gives_the_same_chunks() -> None:
    text = "# A\n\n" + prose(12) + "\n\n## B\n\n" + prose(9, start=200)

    assert chunk(text) == chunk(text)
