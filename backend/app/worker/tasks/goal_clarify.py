"""`goal_clarify`: the next turn of the goal conversation (P3-04, SCREENS §10.2, D-102).

One interactive job a turn, like Think with me (D-085): the device keeps the conversation on
the draft goal (`metadata.clarify`) and sends its turns; the model reads them and either asks
one more companion question, with quick replies, or says it has enough. Either way it says
what it knows so far (outcome, why, weeks, weekly minutes, the week total, the area).

The model's answer is schema-constrained JSON, streamed so the question shows as it's
written, then validated here (one retry with the error, D-069):
- a question is one sentence ending in "?", about something not yet known or answered;
- "hours a week for all goals" (`week_total`) is asked only while the setting is unset (D-094);
- the weekly-hours question always offers 3–5 h / 6–8 h / 10 or more, and those replies set
  the minutes themselves (numbers don't come from the model when the person tapped one).
After 6 questions it's done whatever the model says, and what's still missing gets a
default marked `assumed` (D-098f). The first question needs no model.

What someone wants from their life is personal: always the local model (D-070).
"""

import json
import re
import time
from dataclasses import dataclass
from datetime import date, datetime
from typing import Annotated, Any

from dateutil.tz import tzlocal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from sqlalchemy import select

from app.db import get_sessionmaker
from app.llm import client, prompts
from app.llm.router import LlmNotConfigured, route
from app.llm.structured import describe
from app.models import Area
from app.schemas.goals import MAX_QUESTIONS, ClarifyAsks
from app.services import jobs as queue
from app.stats import goals as stats
from app.worker.handlers import InvalidOutput, JobContext, Park, handler

OPENER = "What would you like to be true in three months?"  # SCREENS §10.2 step 1
HOURS_REPLIES = {"3–5 h": 240, "6–8 h": 420, "10 or more": 600}  # the middle of each, D-102
WEEK_TOTAL_REPLIES = {"6 h": 360, "10 h": 600, "15 or more": 900}  # for all goals together
# The questions asked when the model can't find the next one itself, in the order a goal
# needs them (why is welcome, not required).
FALLBACK: dict[str, dict[str, Any]] = {
    "timeframe": {
        "question": "By when would you like this to be true?",
        "replies": ["In 3 months", "In 6 months", "In a year"],
    },
    "weekly_hours": {
        "question": "How much time could you give this each week?",
        "replies": list(HOURS_REPLIES),
    },
    "week_total": {
        "question": "And how many hours a week do you have for all your goals together?",
        "replies": list(WEEK_TOTAL_REPLIES),
    },
    "why": {"question": "What makes this matter to you?", "replies": []},
}
REQUIRED_ASKS = ("timeframe", "weekly_hours", "week_total")
DEFAULT_WEEKS = 13  # "in three months"
DEFAULT_WEEKLY_MINUTES = 240  # the middle of the smallest reply
SAVE_EVERY_SECONDS = 0.5
ANSWER_CHARS = 600

# What each kind of question is about, as a field of what's known.
ASKS_FIELD: dict[str, str] = {
    "outcome": "outcome",
    "timeframe": "weeks",
    "why": "why",
    "weekly_hours": "weekly_minutes",
    "week_total": "week_minutes",
}

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
WeekMinutes = Annotated[int, Field(ge=0, le=7 * 24 * 60)]


class KnownGoal(BaseModel):
    """What the conversation has settled so far; null for what it hasn't."""

    model_config = ConfigDict(extra="forbid")

    outcome: Text | None
    why: Text | None
    weeks: Annotated[int, Field(ge=1, le=104)] | None
    weekly_minutes: WeekMinutes | None
    week_minutes: WeekMinutes | None
    area: Text | None


class GoalClarifyOut(BaseModel):
    """The model's turn: what it knows, then done or one more question."""

    model_config = ConfigDict(extra="forbid")

    known: KnownGoal
    done: bool
    asks: ClarifyAsks | None
    question: Annotated[str, StringConstraints(strip_whitespace=True, max_length=220)] | None
    replies: list[Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)]] = Field(
        max_length=4
    )


# ---------------------------------------------------------------- reading the conversation


def turns_text(turns: list[dict[str, Any]]) -> str:
    lines = []
    for n, turn in enumerate(turns, 1):
        answer = " ".join(str(turn.get("answer") or "").split())[:ANSWER_CHARS]
        lines.append(f"Q{n} ({turn['asks']}): {turn['question']}\nA{n}: {answer or '(skipped)'}")
    return "\n".join(lines)


def asked(turns: list[dict[str, Any]]) -> set[str]:
    """What's been asked already, answered or skipped: never asked again (a skip settles it)."""
    return {t["asks"] for t in turns}


def tapped(turns: list[dict[str, Any]], asks: str, replies: dict[str, int]) -> int | None:
    """Minutes from a tapped reply to a question about time, if any."""
    found = None
    for t in turns:
        if t["asks"] == asks and (t.get("answer") or "").strip() in replies:
            found = replies[t["answer"].strip()]
    return found


_QUESTION = re.compile(r'"question"\s*:\s*"((?:[^"\\]|\\.)*)')


def partial_question(raw: str) -> str:
    """The question as far as it's been written, from JSON still streaming."""
    match = _QUESTION.search(raw)
    if not match:
        return ""
    body = match.group(1)
    if body.endswith("\\") and not body.endswith("\\\\"):
        body = body[:-1]
    try:
        return str(json.loads(f'"{body}"'))
    except json.JSONDecodeError:
        return body


# ---------------------------------------------------------------- checking a turn


def still_needed(
    known: dict[str, Any], turns: list[dict[str, Any]], week_total_set: bool
) -> list[str]:
    """What a goal still needs asked, in order: not asked yet, and not told in passing."""
    done = asked(turns)
    return [
        a
        for a in REQUIRED_ASKS
        if a not in done
        and known.get(ASKS_FIELD[a]) is None
        and not (a == "week_total" and week_total_set)
    ]


def fallback(asks: str) -> dict[str, Any]:
    return {"asks": asks} | FALLBACK[asks]


def check(
    out: GoalClarifyOut,
    turns: list[dict[str, Any]],
    week_total_set: bool,
    *,
    last_try: bool = False,
) -> dict[str, Any] | None:
    """The next question, checked; None when the conversation is done.

    A question that breaks a rule is sent back once with the reason (InvalidOutput). On the
    last try, or when the model says it's done while something required was never asked,
    the next needed question is asked from FALLBACK instead, so the conversation never
    stalls on the model."""
    if len(turns) >= MAX_QUESTIONS:
        return None
    known = out.known.model_dump()
    needed = still_needed(known, turns, week_total_set)
    if out.done:
        return fallback(needed[0]) if needed else None
    problem = None
    question = (out.question or "").strip().strip("\"“”'").strip()
    if not question or out.asks is None:
        problem = "Either set done to true, or ask a question and say what it asks."
    elif len(question) < 5 or not question.endswith("?") or question.count("?") > 1:
        problem = f"Ask exactly one short question ending in a question mark. You wrote: {question}"
    elif out.asks in asked(turns):
        problem = (
            f"You already asked about the {out.asks.replace('_', ' ')}; never ask it again. "
            "Ask about something not asked yet, or set done to true."
        )
    elif known.get(ASKS_FIELD[out.asks]) is not None:
        problem = (
            f"You were already told the {out.asks.replace('_', ' ')}; ask only about something "
            "still missing, or set done to true."
        )
    elif out.asks == "week_total" and week_total_set:
        problem = "The hours a week for all goals are already known; don't ask them."
    if problem is not None:
        if not last_try:
            raise InvalidOutput(problem)
        if "why" not in asked(turns) and known.get("why") is None:
            needed.append("why")
        return fallback(needed[0]) if needed else None
    assert out.asks is not None
    if out.asks in ("weekly_hours", "week_total"):
        return fallback(out.asks) | {"question": question}  # the fixed replies
    return {"question": question, "asks": out.asks, "replies": [r for r in out.replies if r]}


def settle(
    out: GoalClarifyOut, turns: list[dict[str, Any]], areas: dict[str, str]
) -> dict[str, Any]:
    """What's known, with a tapped reply to a time question winning over the model, the week
    total only when they were asked it, and an area matched to one of theirs (else none)."""
    known = out.known.model_dump()
    if not any(t["asks"] == "week_total" and (t.get("answer") or "").strip() for t in turns):
        known["week_minutes"] = None  # only ever what they said when asked, never a guess
    for asks, replies in (("weekly_hours", HOURS_REPLIES), ("week_total", WEEK_TOTAL_REPLIES)):
        minutes = tapped(turns, asks, replies)
        if minutes is not None:
            known[ASKS_FIELD[asks]] = minutes
    area = (known.pop("area") or "").strip().casefold()
    known["area_id"] = areas.get(area)
    return known


def fill_defaults(known: dict[str, Any], turns: list[dict[str, Any]]) -> list[str]:
    """Sensible defaults for what's still missing at the end, marked as assumed (D-098f)."""
    assumed: list[str] = []
    if not known.get("outcome"):
        first = next(
            (
                t["answer"].strip()
                for t in turns
                if t["asks"] == "outcome" and (t.get("answer") or "").strip()
            ),
            "",
        )
        known["outcome"] = first[:500] or "A goal of my own"
        assumed.append("outcome")
    if not known.get("weeks"):
        known["weeks"] = DEFAULT_WEEKS
        assumed.append("weeks")
    if known.get("weekly_minutes") is None:
        known["weekly_minutes"] = DEFAULT_WEEKLY_MINUTES
        assumed.append("weekly_minutes")
    return assumed


# ---------------------------------------------------------------- the prompt's context


def _hours(minutes: int) -> str:
    h = minutes / 60
    return f"{h:g} h"


@dataclass
class Around:
    """What the prompt says besides the conversation: the person's areas, goals and time."""

    areas: list[str]
    running: list[dict[str, Any]]  # `stats.running_goals`
    week_total: int | None  # the hours a week for all goals, in minutes
    busy: int  # this week's calendar events, in minutes


def prompt_variables(turns: list[dict[str, Any]], around: Around, today: date) -> dict[str, str]:
    """The prompt's variables (the evals build theirs here too, P3-15)."""
    goal_lines = [
        f"- {g['title']}: {_hours(g['weekly_minutes'])} a week given, "
        f"{_hours(g['planned_minutes'])} planned"
        for g in around.running
    ]
    total = around.week_total
    left = MAX_QUESTIONS - len(turns)
    done_asks = asked(turns)
    return {
        "areas": ", ".join(around.areas) or "none yet",
        "goals": "\n".join(goal_lines) or "- none yet",
        "week_total": (
            f"{_hours(total)} (already known: never ask it)"
            if total is not None
            else "not known yet: ask it once, after this goal's weekly hours (asks: week_total)"
        ),
        "busy": (
            f"{_hours(around.busy)} of calendar events this week"
            if around.busy
            else "not connected"
        ),
        "today": today.isoformat(),
        "asked": ", ".join(a for a in ASKS_FIELD if a in done_asks) or "nothing yet",
        "not_asked": ", ".join(
            a
            for a in ASKS_FIELD
            if a not in done_asks and not (a == "week_total" and total is not None)
        )
        or "nothing: set done to true",
        "turns": turns_text(turns),
        "left": (
            f"{left} more at most"
            if left > 0
            else "none: set done to true and fill in what you know"
        ),
    }


async def _context(week_start: date) -> tuple[Around, dict[str, str]]:
    """What's around the conversation, and the areas' ids by name."""
    async with get_sessionmaker()() as session:
        area_rows = list(
            await session.scalars(
                select(Area).where(Area.deleted_at.is_(None), Area.archived_at.is_(None))
            )
        )
        around = Around(
            areas=[str(a.name) for a in area_rows],
            running=await stats.running_goals(session),
            week_total=await stats.week_total(session, week_start),
            busy=await stats.busy_minutes(session, week_start),
        )
    return around, {str(a.name).casefold(): str(a.id) for a in area_rows}


async def _report(ctx: JobContext, output: dict[str, Any]) -> None:
    async with get_sessionmaker()() as session, session.begin():
        await queue.report(session, ctx.job_id, ctx.attempt, output)


@handler("goal_clarify", uses_llm=True)
async def goal_clarify(ctx: JobContext) -> dict[str, Any]:
    turns: list[dict[str, Any]] = list(ctx.input.get("turns") or [])
    if not turns:
        opener = {"question": OPENER, "asks": "outcome", "replies": []}
        return {"partial": False, "done": False, "turn": opener, "known": None, "assumed": []}

    today = datetime.now(tzlocal()).date()
    around, areas = await _context(stats.week_start_of(today))
    variables = prompt_variables(turns, around, today)
    prompt = prompts.load("goal_clarify")
    try:
        chosen = route(prompt.task, private=True)  # someone's own goals stay on the laptop
    except LlmNotConfigured as exc:
        raise Park(str(exc)) from exc
    ctx.record_prompt(prompt.task, prompt.version_label, chosen.model)

    raw = ""
    shown = ""
    saved_at = time.monotonic()
    try:
        async for piece in client.chat_json_stream(
            chosen,
            prompt.messages(variables, ctx.previous_error),
            GoalClarifyOut.model_json_schema(),
            name="GoalClarifyOut",
            temperature=prompt.temperature,
            max_tokens=prompt.max_tokens,
        ):
            raw += piece
            question = partial_question(raw)
            if question != shown and time.monotonic() - saved_at >= SAVE_EVERY_SECONDS:
                await _report(ctx, {"partial": True, "turn": {"question": question}})
                shown, saved_at = question, time.monotonic()
        try:
            out = GoalClarifyOut.model_validate_json(raw)
        except ValidationError as exc:
            raise InvalidOutput(describe(exc, raw)) from exc
        turn = check(out, turns, around.week_total is not None, last_try=ctx.attempt >= 2)
    except Exception:
        # Only a checked turn is kept: clear the partial question before the retry.
        await _report(ctx, {"partial": True, "turn": {"question": ""}})
        raise
    known = settle(out, turns, areas)
    assumed = fill_defaults(known, turns) if turn is None else []
    return {
        "partial": False,
        "done": turn is None,
        "turn": turn,
        "known": known,
        "assumed": assumed,
    }
