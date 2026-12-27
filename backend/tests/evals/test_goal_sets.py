"""The goal tasks' eval sets and scoring (P3-15), without a model.

Every case is answered here by hand-made rules, so a case nobody could pass can't get in;
then each property is shown to catch what it's for.
"""

import json
import math
from collections.abc import Iterator
from typing import Any

import httpx2
import pytest

from app.config import get_settings
from app.llm import client
from tests.evals.harness import Case, run_case
from tests.evals.registry import GOAL_TASKS
from tests.test_llm import FakeOllama, completion

CLARIFY, PLAN, NOTE, LIGHTEN = (
    GOAL_TASKS[n] for n in ("goal_clarify", "plan_goal", "adjust_note", "lighten_week")
)


def case_of(task: Any, case_id: str) -> Case:
    return next(c for c in task.cases() if c["id"] == case_id)


def score(task: Any, case: Case, answer: Any) -> tuple[dict[str, bool], dict[str, float]]:
    checks, scores = task.properties(case, task.check(case, json.dumps(answer)))
    return checks, scores


def wrong(task: Any, case: Case, answer: Any) -> set[str]:
    return {k for k, ok in score(task, case, answer)[0].items() if not ok}


# ---------------------------------------------------------------- an ideal answer per case


def ideal_turn(case: Case) -> dict[str, Any]:
    expect = case["expect"]
    known: dict[str, Any] = dict.fromkeys(
        ("outcome", "why", "weeks", "weekly_minutes", "week_minutes", "area")
    )
    known |= {k: round((a + b) / 2) for k, (a, b) in expect.get("numbers", {}).items()}
    known |= {k: f"About {some[0]}" for k, some in expect.get("words", {}).items()}
    known["area"] = expect.get("area")
    asks = None if "done" in expect["next"] else expect["next"][0]
    return {
        "known": known,
        "done": asks is None,
        "asks": asks,
        "question": f"What about the {asks}?" if asks else None,
        "replies": [],
    }


def ideal_plan(case: Case) -> dict[str, Any]:
    expect = case.get("expect", {})
    change = expect.get("change", {})
    weekly = case["goal"]["weekly_minutes"]
    titles = [k for k in expect.get("keep", []) if k not in case["current"]["milestones"]]
    titles += [f"Go {change['there'][0]}"] if "there" in change else []
    titles = titles or ["Work on it"]
    days = [d for d in ("MO", "TU", "WE", "TH", "SA") if d not in change.get("not_on", "").split()][
        : max(1, min(5, weekly // 30))
    ]
    actions = []
    for title in titles:
        each = min(240, max(5, weekly // (len(titles) * len(days))))
        for word, most in change.get("at_most_each", {}).items():
            each = min(each, most) if word in title.lower() else each
        actions.append({"title": title, "days": days, "minutes_each": each})
    steps = [k for k in expect.get("keep", []) if k not in titles] or ["Get there"]
    return {
        "milestones": [{"title": f"Have an {change.get('first_step', 'opening')}"}]
        + [{"title": s} for s in steps],
        "actions": actions,
        "metric_targets": [],
        "first_week": [
            {"title": "One step", "minutes": 20, "task": t} for t in expect.get("tasks", [])
        ],
    }


def ideal_note(case: Case) -> dict[str, Any]:
    done = [i for i in case["week"] if i["done"]]
    if not done:
        note = "A new week is open, and a small first step is plenty."
    else:
        words = [w for w in done[0]["title"].split() if w.lower() not in ("broken", "late")]
        note = f"{' '.join(words)} got its place in the week. That counts."
    return {"note": note, "next_week": []}


def ideal_lighter(case: Case) -> dict[str, Any]:
    """Fewer days first, then shorter sessions, never under ten minutes."""
    planned = sum(
        s["minutes"] if "metric" in s else s["each"] * len(s["days"].split())
        for s in case["weekly"]
    )
    share = case["free"] / planned
    targets = []
    for n, s in enumerate(case["weekly"], 1):
        if "metric" in s:
            minutes = math.floor(s["minutes"] * share)
            value = s["value"] * minutes / s["minutes"]
            targets.append({"target": f"W{n}", "value": value, "minutes_a_week": minutes})
            continue
        days, room = s["days"].split(), s["each"] * len(s["days"].split()) * share
        shortest = min(10, s["each"])
        count = max(1, min(len(days), math.floor(room / shortest)))
        while count > 1 and room / count < 0.6 * s["each"]:
            count -= 1
        each = max(shortest, min(s["each"], math.floor(room / count)))
        targets.append({"target": f"W{n}", "days": days[:count], "minutes_each": each})
    actions = [t for t in targets if "days" in t]
    metrics = sum(t["minutes_a_week"] for t in targets if "days" not in t)
    while metrics + sum(len(t["days"]) * t["minutes_each"] for t in actions) > case["free"]:
        max(actions, key=lambda t: t["minutes_each"])["minutes_each"] -= 1
    return {"summary": "A gentler shape for the week.", "targets": targets}


IDEALS = {
    "goal_clarify": ideal_turn,
    "plan_goal": ideal_plan,
    "adjust_note": ideal_note,
    "lighten_week": ideal_lighter,
}


@pytest.mark.parametrize("name", sorted(IDEALS))
def test_every_case_can_be_passed(name: str) -> None:
    task = GOAL_TASKS[name]
    failed = {}
    for case in task.cases():
        if bad := wrong(task, case, IDEALS[name](case)):
            failed[case["id"]] = bad
    assert failed == {}


@pytest.mark.parametrize("name", sorted(IDEALS))
def test_every_case_reads_as_an_outline_and_every_answer_shows(name: str) -> None:
    task = GOAL_TASKS[name]
    for case in task.cases():
        assert case["tests"] and all(task.outline(case))
        assert task.show(task.check(case, json.dumps(IDEALS[name](case))))


# ---------------------------------------------------------------- what the properties catch


def test_a_turn_that_mishears_or_makes_something_up() -> None:
    case = case_of(CLARIFY, "c05")  # three half-hour runs a week; no timeframe said
    good = ideal_turn(case)
    assert wrong(CLARIFY, case, good | {"known": good["known"] | {"weekly_minutes": 180}}) == {
        "heard"
    }
    case = case_of(CLARIFY, "c06")
    good = ideal_turn(case)
    assert wrong(CLARIFY, case, good | {"known": good["known"] | {"why": "To relax"}}) == {
        "nothing_invented"
    }
    advice = good | {"question": "Great goal! Have you tried setting a timer?"}
    assert wrong(CLARIFY, case, advice) == {"kind"}


def test_the_fixed_question_counts_as_not_its_own() -> None:
    case = case_of(CLARIFY, "c09")  # the timeframe was skipped
    again = ideal_turn(case) | {"asks": "timeframe", "question": "By when, would you say?"}
    from app.worker.handlers import InvalidOutput

    with pytest.raises(InvalidOutput, match="already asked"):
        CLARIFY.check(case, json.dumps(again))
    output = CLARIFY.check_last(case, json.dumps(again))
    checks, scores = CLARIFY.properties(case, output)
    assert all(checks.values()) and output["turn"]["asks"] == "weekly_hours"
    assert scores["own_question"] == 0.0


def test_a_plan_with_practice_twice_or_the_wrong_task() -> None:
    case = case_of(PLAN, "p07")  # guitar, with a practice metric (M1), 7 h
    target = {
        "title": "Practise an hour most days",
        "metric": "M1",
        "value": 300,
        "per": "week",
        "direction": "at_least",
        "minutes_a_week": 300,
    }
    good = ideal_plan(case) | {
        "actions": [{"title": "Listen to the songs", "days": ["SU"], "minutes_each": 60}],
        "metric_targets": [target],
    }
    assert wrong(PLAN, case, good) == set()
    twice = good | {"actions": [{"title": "Practise chords", "days": ["SU"], "minutes_each": 60}]}
    assert wrong(PLAN, case, twice) == {"nothing_twice"}
    mislinked = good | {"first_week": [{"title": "Restring it", "minutes": 20, "task": "T1"}]}
    assert wrong(PLAN, case, mislinked) == {"right_tasks"}  # T1 is running shoes
    light = good | {"metric_targets": [target | {"value": 60, "minutes_a_week": 60}]}
    checks, scores = score(PLAN, case, light)
    assert not checks["uses_hours"] and scores["hours_used"] == pytest.approx(120 / 420)


def test_a_plan_is_not_marked_down_for_things_that_only_look_alike() -> None:
    case = case_of(PLAN, "p01")  # three songs, 7 h; T3 is the library books
    songs = [
        {"title": f"Practise song {n}", "days": [d], "minutes_each": 80}
        for n, d in enumerate(("MO", "WE", "FR"), 1)
    ]

    def first(title: str) -> set[str]:
        step = {"title": title, "minutes": 20, "task": None}
        return wrong(PLAN, case, ideal_plan(case) | {"actions": songs, "first_week": [step]})

    assert first("Record song 1") == set()  # another way of working on it
    assert first("Practise song 1") == {"nothing_twice"}
    assert first("Return library books") == {"right_tasks"}  # without its label, still wrong
    # One that belongs is linked by its name, as Spark does.
    case = case_of(PLAN, "p10")
    step = {"title": "Book a swimming lesson", "minutes": 20, "task": None}
    assert wrong(PLAN, case, ideal_plan(case) | {"first_week": [step]}) == set()


def test_a_change_has_to_be_made_and_the_rest_kept() -> None:
    case = case_of(PLAN, "p25")  # no swimming
    good = ideal_plan(case)
    swim = {"title": "Swim lengths", "days": ["MO"], "minutes_each": 20}
    small = [a | {"minutes_each": 20} for a in good["actions"]]
    assert "change_made" in wrong(PLAN, case, good | {"actions": [*small, swim]})
    assert "rest_kept" in wrong(PLAN, case, good | {"actions": [swim | {"title": "Go cycling"}]})


def test_a_note_has_to_lead_with_what_got_done_and_leave_the_rest() -> None:
    case = case_of(NOTE, "a02")  # chords 3 of 3, restrung; the songs not picked

    def note(text: str) -> set[str]:
        return wrong(NOTE, case, {"note": text, "next_week": []})

    assert note("All 3 of 3 chord sessions happened, and the guitar is restrung.") == set()
    assert note("A quiet, steady week. The chord changes are in place.") == {"leads_with_done"}
    assert note("The chord changes are in place. Picking the songs is waiting.") == {
        "quiet_about_the_rest"
    }
    assert note("The chord changes came along, two of three sessions.") == {"right_counts"}
    assert note("Great work on the chord changes this week!") == {"brief", "no_praise"}
    empty = case_of(NOTE, "a06")

    def quiet(text: str) -> bool:  # as stored: Spark now writes such a note itself
        output = {"note": text, "proposed": [], "shown": []}
        return bool(NOTE.properties(empty, output)[0]["claims_nothing"])

    assert not quiet("You got through a calm week with your camera.")
    assert quiet("No photo walk was completed this week.")  # it claims nothing, if not warmly
    claim = {"note": "The photo walk was completed this week.", "next_week": []}
    assert wrong(NOTE, empty, claim) == set()  # replaced by the fixed line
    daily = case_of(NOTE, "a10")  # Meditate 10 minutes, 7 of 7
    other_form = {"note": "All seven meditation sessions happened.", "next_week": []}
    assert wrong(NOTE, daily, other_form) == set()


def test_a_task_is_linked_only_when_its_the_same_thing() -> None:
    case = case_of(NOTE, "a13")  # T1 Book a swimming lesson, T2 Return library books
    note = ideal_note(case)["note"]

    def linked(title: str, label: str) -> set[str]:
        once = {"title": title, "minutes": 15, "task": label}
        return wrong(NOTE, case, {"note": note, "next_week": [once]})

    assert linked("Book a swimming lesson", "T1") == set()
    assert linked("Buy new goggles", "T1") == {"right_tasks"}
    assert linked("Return library books", "T2") == {"right_tasks"}
    assert linked("Return library books", "") == {"right_tasks"}  # Spark links it by name


def test_a_lighter_week_must_be_what_its_summary_says() -> None:
    case = case_of(LIGHTEN, "l01")  # chords MO WE FR, 30 min each; 45 min free

    def lighter(summary: str, days: list[str], each: int) -> tuple[dict[str, bool], Any]:
        change = {"target": "W1", "days": days, "minutes_each": each}
        answer = {"summary": "Lighter.", "targets": [change]}
        output = LIGHTEN.check(case, json.dumps(answer))
        assert LIGHTEN.properties(case, output)[0]["summary_true"]  # what Spark writes
        return LIGHTEN.properties(case, output | {"summary": summary})

    checks, scores = lighter("Two 20-minute sessions instead of three.", ["MO", "FR"], 20)
    assert all(checks.values()) and scores == {"fits_unaided": 1.0}
    # Its sums didn't fit, so the code scaled it: the summary now says something untrue.
    checks, scores = lighter("Two 30-minute sessions.", ["MO", "FR"], 30)
    assert checks["summary_true"] is False and scores == {"fits_unaided": 0.0}
    # A number is true only of what it counts: 1 is no session count here.
    assert not lighter("One 20-minute session.", ["MO", "FR"], 20)[0]["summary_true"]
    assert lighter("Two sessions of about 21 minutes.", ["MO", "FR"], 20)[0]["summary_true"]
    assert not lighter("Two hours in all.", ["MO", "FR"], 20)[0]["summary_true"]
    checks, _ = lighter("Three short sessions.", ["MO", "WE", "FR"], 5)
    assert not checks["uses_the_time"] and not checks["sessions_worth_it"]


def test_a_summary_may_name_what_the_title_says() -> None:
    case = case_of(LIGHTEN, "l12")  # "Read two papers" on a Saturday
    output = LIGHTEN.check(case, json.dumps(ideal_lighter(case)))
    said = output | {"summary": "One paper instead of two."}
    assert LIGHTEN.properties(case, said)[0]["summary_true"]


# ---------------------------------------------------------------- asked as the worker asks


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


async def test_a_plan_over_budget_gets_the_lighter_try(fake_ollama: FakeOllama) -> None:
    case = case_of(PLAN, "p21")  # 3 h a week
    fits = ideal_plan(case)
    long = fits | {"actions": [{"title": "Play", "days": ["MO", "TU", "WE"], "minutes_each": 120}]}
    fake_ollama.replies = [completion(json.dumps(long)), completion(json.dumps(fits))]

    result = await run_case(PLAN, case, "gemma4:e4b")

    assert result.keep and not result.retried
    first, second = (b["messages"][1]["content"] for b in fake_ollama.bodies())
    assert "Budget: (none)" in first and "fit everything in 3 h a week" in second

    # A lighter try that can't be used leaves the first plan standing, as in Spark.
    fake_ollama.replies = [completion(json.dumps(long)), completion("{}")]
    kept = await run_case(PLAN, case, "gemma4:e4b")
    assert kept.valid and kept.checks["fits"] is False


async def test_the_conversation_falls_back_on_its_retry(fake_ollama: FakeOllama) -> None:
    case = case_of(CLARIFY, "c09")
    again = ideal_turn(case) | {"asks": "timeframe", "question": "By when, would you say?"}
    fake_ollama.replies = [completion(json.dumps(again))] * 2
    result = await run_case(CLARIFY, case, "gemma4:e4b")
    assert (result.valid, result.retried, result.keep) == (True, True, True)
    assert result.scores == {"own_question": 0.0}
