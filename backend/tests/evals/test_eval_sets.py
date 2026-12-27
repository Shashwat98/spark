"""The eval sets and their scoring (P2-24, D-090), without a model.

Every set builds its prompts; the scoring is checked on hand-made answers, good and bad;
`run_case` asks a fake Ollama the way the worker asks the real one. The real runs are
`scripts/eval.py run` (docs/evals/models.md).
"""

import json
from collections.abc import Iterator
from typing import Any

import httpx2
import pytest

from app.config import get_settings
from app.llm import client, prompts
from tests.evals.harness import Case, run_case
from tests.evals.registry import TASKS
from tests.evals.tasks import copied, mentions, same_value
from tests.test_llm import FakeOllama, completion

MIN_CASES = 25


def case_of(task: str, case_id: str) -> Case:
    return next(c for c in TASKS[task].cases() if c["id"] == case_id)


def score(task: str, case: Case, answer: Any) -> tuple[dict[str, bool], dict[str, float]]:
    raw = answer if isinstance(answer, str) else json.dumps(answer)
    return TASKS[task].properties(case, TASKS[task].check(case, raw))


@pytest.mark.parametrize("name", sorted(TASKS))
def test_every_set_has_enough_distinct_cases_that_build_their_prompt(name: str) -> None:
    task = TASKS[name]
    cases = task.cases()
    assert len(cases) >= MIN_CASES
    assert len({c["id"] for c in cases}) == len(cases)
    prompt = prompts.load(name)
    for case in cases:
        prompt.messages(task.variables(case))  # every variable the prompt names is there
        if not task.stream:
            task.output_model(case).model_json_schema()


def test_every_quick_log_expectation_is_an_answer_that_validates_and_keeps() -> None:
    task = TASKS["map_quick_log"]
    for case in task.cases():
        numbers = {
            label: n
            for n, label in enumerate(
                (m.get("name") and f"{m['tracker']} · {m['name']}") or m["tracker"]
                for m in case["metrics"]
            )
        }
        ideal = {
            "logs": [
                {"metric": numbers[e["metric"]] + 1, "value": e["value"]} for e in case["expect"]
            ]
        }
        checks, _ = score("map_quick_log", case, ideal)
        assert all(checks.values()), (case["id"], checks)


def test_quick_log_values_are_compared_by_type() -> None:
    assert same_value("duration", 30, 30) and same_value("number", 7, 7.5) is False
    assert same_value("number", 8200, 8200) and not same_value("number", True, 1)
    assert same_value("boolean", False, False) and not same_value("boolean", 0, False)
    assert same_value("choice", "yoga", "Yoga")
    assert same_value("text", "Sunny walk with Sam", "the sunny walk with Sam")


def test_a_wrong_quick_log_metric_is_not_a_keep() -> None:
    case = case_of("map_quick_log", "a01")  # "Played guitar for half an hour"
    checks, _ = score("map_quick_log", case, {"logs": [{"metric": 5, "value": 30}]})  # Reading
    assert checks == {"right_metrics": False, "right_values": False}


def test_link_suggestions_follow_the_production_thresholds() -> None:
    case: Case = {
        "subject": {"type": "idea", "title": "Sail", "text": "A sail."},
        "candidates": [
            {
                "type": "source",
                "title": "Solar sail",
                "snippet": "…",
                "similarity": 0.8,
                "related": True,
            },
            {
                "type": "note",
                "title": "Sourdough",
                "snippet": "…",
                "similarity": 0.6,
                "related": False,
            },
        ],
    }
    good = {
        "verdicts": [
            {
                "n": 1,
                "reason": "Same thing.",
                "related": True,
                "type": "relates_to",
                "strength": "strong",
            },
            {
                "n": 2,
                "reason": "Bread.",
                "related": False,
                "type": "relates_to",
                "strength": "weak",
            },
        ]
    }
    assert score("link_judge", case, good) == (
        {"suggestions_right": True, "found_one": True},
        {"agreement": 1.0},
    )
    wrong = json.loads(json.dumps(good))
    wrong["verdicts"][1] |= {"related": True, "strength": "strong"}
    checks, scores = score("link_judge", case, wrong)
    assert checks["suggestions_right"] is False and scores["agreement"] == 0.5


def test_a_judge_that_skips_a_candidate_is_invalid() -> None:
    from app.worker.handlers import InvalidOutput

    case: Case = {
        "subject": {"type": "idea", "title": "Sail", "text": "A sail."},
        "candidates": [
            {"type": "source", "title": "A", "snippet": "…", "similarity": 0.8, "related": True},
            {"type": "source", "title": "B", "snippet": "…", "similarity": 0.8, "related": True},
        ],
    }
    one = {
        "verdicts": [
            {"n": 1, "reason": "Yes.", "related": True, "type": "extends", "strength": "some"}
        ]
    }
    with pytest.raises(InvalidOutput):
        TASKS["link_judge"].check(case, json.dumps(one))


def test_chat_is_right_when_it_cites_the_expected_note_or_declines_without_it() -> None:
    case: Case = {
        "q": "How does a solar sail produce thrust?",
        "passages": "[1] Solar sail - Wikipedia\nLight pushes.\n\n[2] Sourdough\nBread.",
        "titles": ["Solar sail - Wikipedia", "Sourdough"],
        "expect": ["Solar sail"],
    }
    assert score("chat_notes", case, "Light pressure pushes the sail [1].")[0] == {"right": True}
    assert score("chat_notes", case, "It's about bread [2].")[0] == {"right": False}
    assert score("chat_notes", case, "Your notes don't say.")[0] == {"right": False}
    unanswerable = case | {"expect": []}
    assert score("chat_notes", unanswerable, "Your notes don't say.")[0] == {"right": True}


def test_think_questions_must_be_open_kind_and_new() -> None:
    case = case_of("think_question", "t21")  # one question already asked
    good = "What would make a Tuesday feel different?"
    assert all(score("think_question", case, good)[0].values())
    checks, _ = score("think_question", case, "Do you think you should try a new hobby?")
    assert checks["open"] is False and checks["no_advice"] is False
    checks, _ = score(
        "think_question", case, "What does the same Tuesday feel like from the inside?"
    )
    assert checks["new"] is False
    checks, _ = score("think_question", case, "That's great, what changed?")
    assert checks["no_praise"] is False


def test_distill_checks_count_copies_links_and_topics() -> None:
    case = case_of("distill_journal", "d02")  # metronome ladder, eyes closed
    good = {
        "proposals": [
            {
                "type": "idea",
                "title": "Slow eyes-closed run",
                "body": "A very slow pass with closed eyes may help the next clean run.",
                "links": [1],
            }
        ]
    }
    assert all(score("distill_journal", case, good)[0].values())
    bad = {
        "proposals": [
            {
                "type": "note",
                "title": "Bach",
                "body": "I noticed that playing it once very slowly with my eyes closed helped.",
                "links": [3],
            }
        ]
    }
    checks, _ = score("distill_journal", case, bad)
    assert checks["no_copy"] is False and checks["links_fit"] is False and checks["covers"] is True
    assert copied(
        "one two three four five six seven eight", "zero one two three four five six seven eight"
    )
    assert not copied("one two three four five six seven", "one two three four five six seven")


def test_companion_numbers_belong_to_today_unless_the_note_says_otherwise() -> None:
    case = case_of("companion_note", "n02")  # today 6.5 h and 4 of 5; yesterday 7 h
    assert all(
        score("companion_note", case, "6.5 hours of sleep, a run done and a 4 for mood.")[
            0
        ].values()
    )
    checks, _ = score("companion_note", case, "Sleep came to 7 hours and a run is done.")
    assert checks["right_day"] is False
    assert score("companion_note", case, "Yesterday had 7 hours of sleep; today a run.")[0][
        "right_day"
    ]


def test_sketches_must_cover_the_expected_trackers_with_their_cadence() -> None:
    case = case_of("sketch_trackers", "s02")  # run on Tue and Sat, how far
    tracker = {
        "name": "Run",
        "cadence": "days",
        "days": [2, 6],
        "metrics": [{"name": "Distance", "type": "number", "unit": "km"}],
    }
    good = {"areas": [{"name": "Health", "trackers": [tracker]}]}
    assert all(score("sketch_trackers", case, good)[0].values())
    weekly = {
        "areas": [{"name": "Health", "trackers": [tracker | {"cadence": "weekly", "days": [2]}]}]
    }
    assert score("sketch_trackers", case, weekly)[0]["cadence_right"] is False
    named = {
        "areas": [
            {
                "name": "Health",
                "trackers": [tracker | {"metrics": [{"name": "Number", "type": "number"}]}],
            }
        ]
    }
    assert score("sketch_trackers", case, named)[0]["no_type_names"] is False


def test_research_terms_match_as_words() -> None:
    assert mentions("Hall thrusters on krypton", "hall thruster")
    assert not mentions("shallow water", "hall")
    case = case_of("research_form", "r01")
    form = {
        "core_question": "Can a solar sail use an ion thruster for station-keeping?",
        "terms": ["solar sail", "ion thruster", "station-keeping", "radiation pressure", "orbit"],
        "subfields": ["astrodynamics"],
        "queries": ["solar sail ion thruster hybrid", "radiation pressure station keeping"],
    }
    checks, scores = score("research_form", case, form)
    assert checks == {"uses_terms": True} and scores["terms_used"] == 1.0


# ---------------------------------------------------------------- run_case, as the worker asks


@pytest.fixture
def fake_ollama(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeOllama]:
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
    get_settings.cache_clear()
    fake = FakeOllama()
    client.use_transport(httpx2.MockTransport(fake))
    yield fake
    client.use_transport(None)
    monkeypatch.undo()
    get_settings.cache_clear()


async def test_run_case_asks_the_named_model_with_the_tasks_prompt(fake_ollama: FakeOllama) -> None:
    case = case_of("map_quick_log", "a01")
    fake_ollama.replies = [completion('{"logs": [{"metric": 3, "value": 30}]}')]

    result = await run_case(TASKS["map_quick_log"], case, "gemma4:e4b")

    assert (result.valid, result.retried, result.keep) == (True, False, True)
    assert result.output == {"logs": [{"metric": "Guitar", "value": 30}]}
    assert result.prompt == "map_quick_log v1"
    [body] = fake_ollama.bodies()
    assert body["model"] == "gemma4:e4b"
    assert body["response_format"]["type"] == "json_schema"
    assert "Played guitar for half an hour" in body["messages"][1]["content"]


async def test_run_case_retries_once_with_the_error_then_gives_up(fake_ollama: FakeOllama) -> None:
    case = case_of("map_quick_log", "a01")
    fake_ollama.replies = [
        completion('{"logs": [{"metric": 9, "value": 30}]}'),
        completion('{"logs": [{"metric": 3, "value": 30}]}'),
    ]
    result = await run_case(TASKS["map_quick_log"], case, "qwen3.5:4b")
    assert (result.valid, result.retried) == (True, True)
    retry = fake_ollama.bodies()[1]["messages"][1]["content"]
    assert "couldn't be used" in retry and "metric must be 1 to 6" in retry

    fake_ollama.replies = [completion('{"logs": [{"metric": 9, "value": 1}]}')] * 2
    failed = await run_case(TASKS["map_quick_log"], case, "qwen3.5:4b")
    assert (failed.valid, failed.keep, failed.checks) == (False, False, {})
    assert failed.error is not None and "metric must be 1 to 6" in failed.error
