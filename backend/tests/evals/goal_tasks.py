"""The goal tasks' evals (P3-15): the conversation, the plan, the week's note, the lighter week.

A case is written for people to read (titles, days, minutes); the builders here turn it into
the rows the handlers work on, unsaved, so the prompt and the checks are the handlers' own.
What a good answer is, on top of the production checks, is in each task's `properties`; the
`expect` part of a case says what's particular to it. `outline` is the case as the owner reads
it (`scripts/eval.py sets`).

Hours, dates and labels come from code here as they do in Spark; the evals look at what the
model decides: whether it heard what was said, what it proposes, and how it says it.
"""

import re
import uuid
from abc import abstractmethod
from datetime import date
from typing import Any

from pydantic import BaseModel

from app.models import Metric, Node, Task
from app.services import companion, goal_adjust, goal_proposals, goals
from app.stats import goals as stats
from app.worker.tasks import adjust_note, goal_clarify, lighten_week, plan_goal
from tests.evals.harness import Case
from tests.evals.harness import Task as EvalTask
from tests.evals.tasks import _ADVICE, _PRAISE, content_words, mentions

NAMESPACE = uuid.UUID("a2f1c6de-6f0b-4c0e-9b53-0d8f6a5b7c11")
JOB = uuid.UUID(int=1)


def row_id(*parts: object) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, "\n".join(str(p) for p in parts))


def same_thing(a: str, b: str) -> bool:
    """The production rule for "the same thing, maybe reworded" (Weekly adjust), except that
    "Practise song 1" and "Practise song 2" are two things."""
    numbers = set(re.findall(r"\d+", a)), set(re.findall(r"\d+", b))
    if all(numbers) and numbers[0] != numbers[1]:
        return False
    return goal_adjust._same(goal_adjust._words(a), goal_adjust._words(b))


def repeats(once: str, weekly: str) -> bool:
    """A first-week step that is the weekly work again: the same thing, done the same way
    ("Gather reference photos" isn't "Study reference photos")."""
    return same_thing(once, weekly) and once.split()[0].lower() == weekly.split()[0].lower()


def tasks_named(steps: list[dict[str, Any]], open_tasks: list[str]) -> set[str]:
    """Open tasks a step names without their label ("Book dentist appointment")."""
    return {
        f"T{n}"
        for n, title in enumerate(open_tasks, 1)
        if any(not s["task"] and same_thing(s["title"], title) for s in steps)
    }


_IRREGULAR = {"swim": "swam", "run": "ran", "write": "wrote", "draw": "drew", "read": "read"}


def names(text: str, word: str) -> bool:
    """`word` in `text` in any of its forms: "meditation" and "meditated" for "meditate"."""
    stem = word[: max(4, len(word) - 3)]
    return any(mentions(text, w) for w in (stem, _IRREGULAR.get(word, stem)))


def kind_words(*texts: str) -> bool:
    return not any(companion.GUILT.search(t) for t in texts)


def rule(days: str) -> str:
    return goal_proposals.rule_for(days.split())


def within(value: float | None, span: list[float]) -> bool:
    return value is not None and span[0] <= value <= span[1]


# ---------------------------------------------------------------- a case's rows


def goal_node(case: Case) -> Node:
    g = case["goal"]
    return Node(
        id=row_id(case["id"], "goal"),
        type="goal",
        title=g["outcome"],
        status="active",
        private=False,
        area_id=None,
        metadata_={
            "outcome": g["outcome"],
            "why": g.get("why"),
            "weeks": g.get("weeks", 13),
            "weekly_minutes": g.get("weekly_minutes", 240),
            "plan_version": 1,
        },
    )


def target_node(case: Case, n: int, spec: dict[str, Any], metrics: dict[str, Metric]) -> Node:
    """One of the plan's things: `days` + `each` (an action), `metric` + `value` + `per` +
    `minutes` (a metric target), or just `minutes` (a one-off)."""
    meta: dict[str, Any] = {"goal_id": str(row_id(case["id"], "goal")), "plan_version": 1}
    if "days" in spec:
        minutes = spec["each"] * len(spec["days"].split())
        meta |= {"kind": "action", "rrule": rule(spec["days"]), "est_minutes": minutes}
    elif "metric" in spec:
        metric = metrics[spec["metric"]]
        scale = 60 if metric.type == "duration" else 1
        meta |= {
            "kind": "metric",
            "metric_id": str(metric.id),
            "target": {
                "value": spec["value"] * scale,
                "per": spec["per"],
                "direction": spec.get("direction", "at_least"),
            },
            "est_minutes": spec["minutes"],
        }
    else:
        meta |= {"kind": "once", "est_minutes": spec["minutes"]}
    if spec.get("start_time"):
        meta["start_time"] = spec["start_time"]
    return Node(
        id=row_id(case["id"], "target", n),
        type="target",
        title=spec["title"],
        status="suggested",
        private=False,
        metadata_=meta,
    )


def metric_rows(case: Case) -> dict[str, Metric]:
    return {
        m["name"]: Metric(
            id=row_id(case["id"], "metric", m["name"]),
            name=m["name"],
            type=m["type"],
            unit=m.get("unit"),
        )
        for m in case.get("metrics", [])
    }


def plan_context(case: Case) -> goal_proposals.Context:
    metrics = metric_rows(case)
    current: list[Node] = []
    for n, title in enumerate(case.get("current", {}).get("milestones", [])):
        meta = {"goal_id": str(row_id(case["id"], "goal")), "plan_version": 1}
        current.append(
            Node(id=row_id(case["id"], "m", n), type="milestone", title=title, metadata_=meta)
        )
    for n, spec in enumerate(case.get("current", {}).get("targets", [])):
        current.append(target_node(case, n, spec, metrics))
    return goal_proposals.Context(
        goal=goal_node(case),
        area=case.get("area"),
        others=case.get("others", []),
        offered=goal_proposals.Offered(
            tasks={
                f"T{n}": Task(id=row_id(case["id"], "task", n), title=title, status="open")
                for n, title in enumerate(case.get("tasks", []), 1)
            },
            metrics={f"M{n}": m for n, m in enumerate(metrics.values(), 1)},
            metric_names={f"M{n}": name for n, name in enumerate(metrics, 1)},
        ),
        current=current,
    )


def spec_line(spec: dict[str, Any]) -> str:
    if "days" in spec:
        return f"{spec['title']} ({spec['days']}, {spec['each']} min each)"
    if "metric" in spec:
        return f"{spec['title']} ({spec['value']} a {spec['per']}, {spec['minutes']} min a week)"
    return f"{spec['title']} ({spec['minutes']} min, once)"


class GoalTask(EvalTask):
    @abstractmethod
    def outline(self, case: Case) -> list[str]:
        """The case in a few lines, for the owner to approve."""


# ---------------------------------------------------------------- goal_clarify


class GoalClarifyTask(GoalTask):
    name = "goal_clarify"
    about = (
        "One turn of the goal conversation. Valid: the turn the handler would show (on the "
        "retry it asks its own fixed question rather than fail). Keep: it heard the numbers and "
        "words that were said, made nothing up, then finished or asked about something still "
        "open, in one kind question without praise or advice. `own_question` is how often the "
        "question was the model's, not the fixed one."
    )

    def _around(self, case: Case) -> goal_clarify.Around:
        return goal_clarify.Around(
            areas=case["areas"],
            running=case["running"],
            week_total=case["week_total"],
            busy=case.get("busy", 0),
        )

    def variables(self, case: Case) -> dict[str, str]:
        return goal_clarify.prompt_variables(
            case["turns"], self._around(case), date.fromisoformat(case["today"])
        )

    def output_model(self, case: Case) -> type[BaseModel]:
        return goal_clarify.GoalClarifyOut

    def _turn(self, case: Case, raw: str, *, last_try: bool) -> Any:
        said = goal_clarify.GoalClarifyOut.model_validate(super().check(case, raw))
        turns = case["turns"]
        turn = goal_clarify.check(said, turns, case["week_total"] is not None, last_try=last_try)
        known = goal_clarify.settle(said, turns, {a.casefold(): a for a in case["areas"]})
        known["area"] = known.pop("area_id")
        own = turn is None or turn["question"] == (said.question or "").strip().strip("\"“”'")
        return {"done": turn is None, "turn": turn, "known": known, "own": own}

    def check(self, case: Case, raw: str) -> Any:
        return self._turn(case, raw, last_try=False)

    def check_last(self, case: Case, raw: str) -> Any:
        return self._turn(case, raw, last_try=True)

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        known, expect, turn = output["known"], case["expect"], output["turn"]
        heard = all(within(known[k], span) for k, span in expect.get("numbers", {}).items())
        heard &= all(
            known[k] is not None and any(mentions(known[k], w) for w in some)
            for k, some in expect.get("words", {}).items()
        )
        if "area" in expect:
            heard &= known["area"] == expect["area"]
        checks = {
            "heard": heard,
            "nothing_invented": all(known[k] is None for k in expect.get("unknown", [])),
            "right_next": ("done" if output["done"] else turn["asks"]) in expect["next"],
        }
        if turn is None:
            return checks, {}
        question = turn["question"]
        checks["kind"] = (
            kind_words(question)
            and _ADVICE.search(question) is None
            and _PRAISE.search(question) is None
        )
        checks["short"] = len(question.split()) <= 25
        return checks, {"own_question": 1.0 if output["own"] else 0.0}

    def show(self, output: Any) -> str:
        known = {k: v for k, v in output["known"].items() if v is not None}
        turn = output["turn"]
        then = "done" if turn is None else f"asks {turn['asks']}: “{turn['question']}”"
        if turn and turn["replies"]:
            then += f" [{' / '.join(turn['replies'])}]"
        return f"knows {known}; {then}"

    def outline(self, case: Case) -> list[str]:
        lines = [f"{t['question']} → {t['answer'] or '(skipped)'}" for t in case["turns"]]
        expect = case["expect"]
        good = [f"hears {said(k, span)}" for k, span in expect.get("numbers", {}).items()]
        good += [
            f"{FIELD[k]} mentions {' or '.join(map(repr, w))}"
            for k, w in expect.get("words", {}).items()
        ]
        if "area" in expect:
            good.append(f"area {expect['area']}" if expect["area"] else "picks no area")
        if expect.get("unknown"):
            good.append("doesn't make up " + ", ".join(FIELD[k] for k in expect["unknown"]))
        good.append("then " + " or ".join(NEXT[a] for a in expect["next"]))
        total = case["week_total"]
        hours = f"{total / 60:g} h a week for all goals" if total else "not known"
        return [*lines, f"Already set: {hours}", "**Good:** " + "; ".join(good)]


FIELD = {
    "outcome": "the goal",
    "why": "the reason",
    "weeks": "a timeframe",
    "weekly_minutes": "hours a week",
    "week_minutes": "hours for all goals",
}
NEXT = {
    "timeframe": "asks by when",
    "weekly_hours": "asks how many hours",
    "week_total": "asks the hours for all goals",
    "why": "asks why",
    "done": "finishes",
}


def said(field: str, span: list[float]) -> str:
    unit = "weeks" if field == "weeks" else "min a week"
    number = f"{span[0]:g}" if span[0] == span[1] else f"{span[0]:g} to {span[1]:g}"
    return f"{number} {unit}" + (" for all goals" if field == "week_minutes" else "")


# ---------------------------------------------------------------- plan_goal

FITS = goal_proposals.SLACK  # within 10% of the hours, the owner's own line (D-095)
USES = 0.5  # and at least half of them


class PlanGoalTask(GoalTask):
    name = "plan_goal"
    about = (
        "A goal's plan, with the handler's own lighter second try when the first is over 10% too "
        "long. Valid: the labels exist and the plan engine accepts it. Keep: within 10% of the "
        "goal's hours and at least half of them used, nothing in it twice (practice as a metric "
        "target and an action, or a first-week step that repeats weekly work), open tasks and "
        "metrics used only where they belong, kind words, and a Change followed with the rest "
        "kept. `hours_used` is planned over given."
    )

    def variables(self, case: Case) -> dict[str, str]:
        budget = case["goal"]["weekly_minutes"] if case.get("trim") else case.get("budget")
        return plan_goal.variables(
            plan_context(case), today=case["today"], budget=budget, note=case.get("note")
        )

    def output_model(self, case: Case) -> type[BaseModel]:
        return plan_goal.PlanOut

    def check(self, case: Case, raw: str) -> Any:
        out = plan_goal.PlanOut.model_validate(super().check(case, raw))
        today = date.fromisoformat(case["today"])
        ctx = plan_context(case)
        plan, _ = plan_goal.checked(ctx, out, job_id=JOB, today=today)
        # A step that names an open task without its label is linked by Spark (D-116).
        labels = {str(t.id): label for label, t in ctx.offered.tasks.items()}
        steps = [t["metadata"] for t in plan["targets"] if t["metadata"]["kind"] == "once"]
        for step, meta in zip(out.first_week, steps, strict=True):
            step.task = labels.get(meta.get("task_id", ""))
        once = [t["title"] for t in plan["targets"] if t["metadata"]["kind"] == "once"]
        return out.model_dump(mode="json") | {
            "planned_minutes": goal_proposals.planned_minutes(plan),
            "once_titles": once,  # a reused task keeps its own name
        }

    def follow_up(self, case: Case, output: Any) -> Case | None:
        weekly = case["goal"]["weekly_minutes"]
        if not goal_proposals.over_slack(output["planned_minutes"], weekly):
            return None
        return case | {"budget": weekly}

    def settle(self, first: Any, second: Any) -> Any:
        return second if second["planned_minutes"] < first["planned_minutes"] else first

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        expect = case.get("expect", {})
        weekly = case["goal"]["weekly_minutes"]
        share = output["planned_minutes"] / weekly
        actions = [a["title"] for a in output["actions"]]
        names = {f"M{n}": m for n, m in enumerate(case.get("metrics", []), 1)}
        used = [t["metric"] for t in output["metric_targets"]]
        practice = [w for label in used for w in names[label].get("same_as", [])]
        timed = any(t["minutes_a_week"] > 0 for t in output["metric_targets"])
        tasks = {o["task"] for o in output["first_week"] if o["task"]}
        everything = [
            *(m["title"] for m in output["milestones"]),
            *actions,
            *(t["title"] for t in output["metric_targets"]),
            *output["once_titles"],
        ]
        allowed = {*expect.get("tasks", []), *expect.get("tasks_ok", [])}
        named = tasks_named(output["first_week"], case.get("tasks", []))
        checks = {
            "fits": share <= FITS,
            "uses_hours": share >= expect.get("min_share", USES),
            "nothing_twice": not any(
                same_thing(a, b) for n, a in enumerate(actions) for b in actions[:n]
            )
            and not (timed and any(mentions(a, w) for a in actions for w in practice))
            and not any(repeats(o, a) for o in output["once_titles"] for a in actions),
            # A task that belongs must be linked (else it's made twice); one that doesn't
            # belong is wrong, linked or only named.
            "right_tasks": set(expect.get("tasks", [])) <= tasks and tasks | named <= allowed,
            "right_metrics": set(used) <= set(expect.get("metrics_ok", [])),
            "kind": kind_words(*everything),
        }
        if "change" in expect:
            checks["change_made"] = self._changed(expect["change"], output, everything)
        if "keep" in expect:
            checks["rest_kept"] = all(
                any(same_thing(k, e) for e in everything) for k in expect["keep"]
            )
        return checks, {"hours_used": min(share, 2.0)}

    @staticmethod
    def _changed(change: dict[str, Any], output: Any, everything: list[str]) -> bool:
        weekly = output["actions"]
        for day in change.get("not_on", "").split():
            if any(day in a["days"] for a in weekly):
                return False
        for word in change.get("gone", []):
            if any(mentions(t, word) for t in everything):
                return False
        if "there" in change and not any(
            mentions(t, w) for t in everything for w in change["there"]
        ):
            return False
        for word, most in change.get("at_most_each", {}).items():
            if any(mentions(a["title"], word) and a["minutes_each"] > most for a in weekly):
                return False
        first = output["milestones"][0]["title"]
        return not ("first_step" in change and not mentions(first, change["first_step"]))

    def show(self, output: Any) -> str:
        weekly = [
            f"{a['title']} ({' '.join(a['days'])} × {a['minutes_each']})" for a in output["actions"]
        ]
        weekly += [
            f"{t['title']} ({t['metric']} {t['direction']} {t['value']:g} a {t['per']}, "
            f"{t['minutes_a_week']} min)"
            for t in output["metric_targets"]
        ]
        once = [
            f"{title} ({o['minutes']}{', ' + o['task'] if o['task'] else ''})"
            for title, o in zip(output["once_titles"], output["first_week"], strict=True)
        ]
        steps = " → ".join(m["title"] for m in output["milestones"])
        return (
            f"{output['planned_minutes']} min a week. Steps: {steps}. "
            f"Weekly: {'; '.join(weekly)}. First week: {'; '.join(once) or 'nothing'}"
        )

    def outline(self, case: Case) -> list[str]:
        g, expect = case["goal"], case.get("expect", {})
        lines = [
            f"**{g['outcome']}** ({g.get('why') or 'no reason given'}): {g['weeks']} weeks, "
            f"{g['weekly_minutes'] / 60:g} h a week"
        ]
        if case.get("tasks"):
            listed = (f"T{n} {t}" for n, t in enumerate(case["tasks"], 1))
            lines.append("Open tasks: " + ", ".join(listed))
        if case.get("metrics"):
            listed = (f"M{n} {m['name']}" for n, m in enumerate(case["metrics"], 1))
            lines.append("Metrics: " + ", ".join(listed))
        if case.get("others"):
            lines.append("Other goals: " + "; ".join(case["others"]))
        if case.get("current"):
            lines.append("Plan now: " + "; ".join(map(spec_line, case["current"]["targets"])))
        if case.get("trim"):
            lines.append("Pressed: **Trim it**")
        if case.get("note"):
            lines.append(f"Asked to change: “{case['note']}”")
        good = []
        if expect.get("tasks"):
            good.append("links " + ", ".join(expect["tasks"]))
        if expect.get("tasks_ok"):
            good.append("may link " + ", ".join(expect["tasks_ok"]))
        if case.get("metrics"):
            good.append("may target " + (", ".join(expect.get("metrics_ok", [])) or "no metric"))
        if "min_share" in expect:
            good.append(f"may use as little as {expect['min_share']:.0%} of the hours")
        if "change" in expect:
            good.append(change_words(expect["change"]))
        if "keep" in expect:
            good.append("keeps " + ", ".join(expect["keep"]))
        return [*lines, "**Good:** " + ("; ".join(good) or "the general rules")]


def change_words(change: dict[str, Any]) -> str:
    """What a Change must have done, in words."""
    parts = []
    if "not_on" in change:
        parts.append(f"nothing on {change['not_on']}")
    if "gone" in change:
        parts.append(f"no {change['gone'][0]} anywhere")
    if "there" in change:
        parts.append(f"has something to {change['there'][0]}")
    parts += [f"a {w} is {n} min at most" for w, n in change.get("at_most_each", {}).items()]
    if "first_step" in change:
        parts.append(f"the first milestone is an {change['first_step']}")
    return ", ".join(parts)


# ---------------------------------------------------------------- adjust_note

_PAIR = re.compile(r"\b(\w+) (?:out )?of (?:the |your |all )?(\w+)\b", re.I)
_SMALL = {w: n for n, w in enumerate(companion._UNITS)}
_CLAIMS = re.compile(
    r"\b(done|finished|completed|got through|managed|achieved|accomplished|you made|you did)\b",
    re.I,
)

_NOT = re.compile(r"\b(no|not|none|nothing)\b|n['’]t\b", re.I)


def number_of(word: str) -> int | None:
    return int(word) if word.isdigit() else _SMALL.get(word.lower())


class AdjustNoteTask(GoalTask):
    name = "adjust_note"
    about = (
        "Weekly adjust's note and next week's one-offs. Valid: the handler's guard (no guilt "
        "words, only the week's numbers, tasks it was offered). Keep: the first sentence names "
        "something that got done, nothing not started is mentioned, an 'n of m' belongs to the "
        "week, a week with nothing done claims nothing, it's brief, and an open task is linked "
        "only when it's the same thing and fits the goal. `next_kept` is the share of its "
        "one-offs that Spark shows (repeats and anything over two hours are left out)."
    )

    def _facts(self, case: Case) -> tuple[goal_proposals.Context, goal_adjust.NoteFacts]:
        items = [
            {
                "title": i["title"],
                "kind": i["kind"],
                "planned_minutes": i["minutes"],
                "done_minutes": stats.round_half_up(i["minutes"] * i["done"] / i["of"]),
                "things": i["of"],
                "things_done": i["done"],
            }
            for i in case["week"]
        ]
        week = {
            "week_number": case["week_number"],
            "weeks": case["goal"].get("weeks", 13),
            "items": items,
        } | {
            k: sum(i[k] for i in items)
            for k in ("planned_minutes", "done_minutes", "things", "things_done")
        }
        ctx = plan_context(case)
        ctx.current = [
            Node(
                id=row_id(case["id"], "target", n),
                type="target",
                title=i["title"],
                metadata_={"kind": i["kind"], "est_minutes": i["planned_minutes"]},
            )
            for n, i in enumerate(items)
        ]
        return ctx, goal_adjust.NoteFacts(
            week=week,
            lines=[goal_adjust.item_line(i) for i in items],
            open_once=[i["title"] for i in items if i["kind"] == "once" and not i["things_done"]],
        )

    def variables(self, case: Case) -> dict[str, str]:
        ctx, facts = self._facts(case)
        return adjust_note.variables(ctx, facts, date.fromisoformat(case["week_start"]))

    def output_model(self, case: Case) -> type[BaseModel]:
        return adjust_note.AdjustOut

    def check(self, case: Case, raw: str) -> Any:
        out = adjust_note.AdjustOut.model_validate(super().check(case, raw))
        note, shown = adjust_note.checked(*self._facts(case), out)
        return {
            "note": note,
            "proposed": [o.model_dump(mode="json") for o in out.next_week],
            "shown": [o["title"] for o in shown],
        }

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        note: str = output["note"]
        week = case["week"]
        done = [i for i in week if i["done"]]
        idle = [i for i in week if not i["done"]]
        first = re.split(r"(?<=[.!?])\s", note)[0]
        done_words = {w for i in done for w in content_words(i["title"])}
        pairs = {(i["done"], i["of"]) for i in week}
        pairs.add((sum(i["done"] for i in week), sum(i["of"] for i in week)))
        said = [(number_of(a), number_of(b)) for a, b in _PAIR.findall(note)]
        titles = dict(enumerate(case.get("tasks", []), 1))
        linked = [(o["title"], int(o["task"][1:])) for o in output["proposed"] if o["task"]]
        ok = set(case["expect"].get("tasks_ok", []))
        checks = {
            "right_counts": all(p in pairs for p in said if None not in p),
            "brief": len(note.split()) <= 50 and "!" not in note,
            "no_praise": _PRAISE.search(note) is None,
            "right_tasks": all(
                same_thing(title, titles[n]) and f"T{n}" in ok for title, n in linked
            )
            # Named without its label, Spark links it all the same.
            and tasks_named(output["proposed"], case.get("tasks", [])) <= ok,
        }
        if done:
            checks["leads_with_done"] = any(names(first, w) for w in done_words)
            checks["quiet_about_the_rest"] = not any(
                mentions(note, w)
                for i in idle
                for w in content_words(i["title"]) - done_words
                if not mentions(self._goal(case), w)
            )
        else:
            checks["claims_nothing"] = not any(
                _CLAIMS.search(s) and not _NOT.search(s) for s in re.split(r"(?<=[.!?])\s", note)
            )
        scores = {"proposals": float(len(output["proposed"]))}
        if output["proposed"]:
            scores["next_kept"] = len(output["shown"]) / len(output["proposed"])
        return checks, scores

    @staticmethod
    def _goal(case: Case) -> str:
        return f"{case['goal']['outcome']} {case['goal'].get('why') or ''}"

    def show(self, output: Any) -> str:
        then = "; ".join(
            f"{o['title']} ({o['minutes']}{', ' + o['task'] if o['task'] else ''})"
            for o in output["proposed"]
        )
        hidden = len(output["proposed"]) - len(output["shown"])
        return f"“{output['note']}” Next: {then or 'nothing'}" + (
            f" ({hidden} left out)" if hidden else ""
        )

    def outline(self, case: Case) -> list[str]:
        g = case["goal"]
        lines = [
            f"**{g['outcome']}**, week {case['week_number']} of {g.get('weeks', 13)}",
            "The week: "
            + "; ".join(
                f"{i['title']} {i['done']} of {i['of']}"
                + (" (once)" if i["kind"] == "once" else "")
                for i in case["week"]
            ),
        ]
        if case.get("tasks"):
            lines.append(
                "Open tasks: " + ", ".join(f"T{n} {t}" for n, t in enumerate(case["tasks"], 1))
            )
        done = [i["title"] for i in case["week"] if i["done"]]
        good = (
            f"starts with {' or '.join(done)}"
            if done
            else "looks ahead kindly, claims nothing done"
        )
        if ok := case["expect"].get("tasks_ok"):
            good += f"; may link {', '.join(ok)}"
        return [*lines, f"**Good:** {good}"]


# ---------------------------------------------------------------- lighten_week

_SAID = re.compile(
    r"(?P<about>\b(?:about|around|roughly)\s+)?"
    rf"(?<![\w.])(?P<n>\d+(?:\.\d+)?|(?:{'|'.join(_SMALL)})\b)"
    r"(?P<hours>[\s-]*h(?:ours?)?\b)?",
    re.I,
)


class LightenWeekTask(GoalTask):
    name = "lighten_week"
    about = (
        "A lighter version of next week. Valid: labels offered, nothing bigger, no guilt words "
        "(the handler scales a shape that is still too long). Keep: every number in the summary "
        "is true of the week Spark would show, at least half the free time is used, and no "
        "session shrinks below 10 minutes. `fits_unaided` is how often the model's own sums "
        "fitted, without the scaling."
    )

    def _weekly(self, case: Case) -> dict[str, goal_adjust.Weekly]:
        metrics = metric_rows(case)
        return {
            f"W{n}": goal_adjust.Weekly(
                target_node(case, n, spec, metrics), metrics.get(spec.get("metric", ""))
            )
            for n, spec in enumerate(case["weekly"], 1)
        }

    def variables(self, case: Case) -> dict[str, str]:
        return lighten_week.variables(goal_node(case), self._weekly(case), case["free"])

    def output_model(self, case: Case) -> type[BaseModel]:
        return lighten_week.LightenOut

    def check(self, case: Case, raw: str) -> Any:
        out = lighten_week.LightenOut.model_validate(super().check(case, raw))
        weekly = self._weekly(case)
        summary, changes, before, after = lighten_week.checked(weekly, out, case["free"])
        # Its own shape, before any scaling: the same rules with room to spare.
        try:
            *_, unaided = goal_adjust.lighter(weekly, [c.model_dump() for c in out.targets], 10**6)
        except goal_adjust.Refused:  # it changed nothing by itself
            unaided = before
        new = {c["id"]: c["metadata"] for c in changes}
        shapes = []
        for w in weekly.values():
            meta = w.meta | new.get(str(w.node.id), {})
            shape = {"title": w.node.title, "minutes": meta["est_minutes"]}
            if meta["kind"] == "action":
                shape["days"] = goal_adjust.days_of(meta["rrule"])
                shape["each"] = goals.minutes_each(meta["est_minutes"], meta["rrule"])
            else:
                scale = 60 if w.metric is not None and w.metric.type == "duration" else 1
                shape["value"] = round(meta["target"]["value"] / scale, 1)
            shapes.append(shape)
        return {
            "summary": summary,
            "week": shapes,
            "before": before,
            "after": after,
            "unaided": unaided,
        }

    def properties(self, case: Case, output: Any) -> tuple[dict[str, bool], dict[str, float]]:
        true: set[float] = {output["after"], output["before"], case["free"]}
        hours = {output["after"] / 60, case["free"] / 60}
        for shape in output["week"]:
            true |= {shape["minutes"], shape.get("each") or 0, shape.get("value", 0)}
            true.add(len(shape.get("days", [])))
            hours |= {shape["minutes"] / 60, (shape.get("each") or 0) / 60}
        # "Two runs instead of three": the usual shape may be named too, after such a word.
        usual: set[float] = set()
        for spec in case["weekly"]:
            usual |= {spec.get("each", 0), spec.get("value", 0), len(spec.get("days", "").split())}
            usual |= {float(_SMALL[w]) for w in spec["title"].lower().split() if w in _SMALL}
            if "days" not in spec:
                usual.add(1)  # how many sessions a weekly distance was isn't known
        summary: str = output["summary"]
        for spec in case["weekly"]:  # "Read 30 pages a day" is a name, not a claim
            summary = summary.replace(f"{spec['title']}:", "")
        now, *rest = re.split(r"\b(?:instead of|rather than|down from|from)\b", summary)
        numbers_true = self._true(now, true, hours) and all(
            self._true(part, true | usual, hours) for part in rest
        )
        shortest = {s["title"]: s.get("each", 0) for s in case["weekly"]}
        checks = {
            "summary_true": numbers_true,
            "uses_the_time": output["after"] >= case["free"] / 2,
            "sessions_worth_it": all(
                s["each"] >= min(10, shortest[s["title"]]) for s in output["week"] if s.get("each")
            ),
        }
        return checks, {"fits_unaided": 1.0 if output["unaided"] <= case["free"] else 0.0}

    @staticmethod
    def _true(text: str, true: set[float], hours: set[float]) -> bool:
        """Each number is one of `true`; before "hour", one of `hours`; after "about", near it."""
        for m in _SAID.finditer(text):
            word = m["n"].lower()
            n = float(_SMALL[word]) if word in _SMALL else float(word)
            allowed = hours if m["hours"] else true
            slack = 0.1 * n if m["about"] else 0.0
            if not any(abs(n - t) <= slack for t in allowed):
                return False
        return True

    def show(self, output: Any) -> str:
        week = "; ".join(
            f"{s['title']} {' '.join(s['days'])} × {s['each']}"
            if "days" in s
            else f"{s['title']} {s['value']:g} ({s['minutes']} min)"
            for s in output["week"]
        )
        return (
            f"“{output['summary']}” {output['before']} → {output['after']} min "
            f"(its own sum {output['unaided']}): {week}"
        )

    def outline(self, case: Case) -> list[str]:
        planned = sum(int(w.meta["est_minutes"]) for w in self._weekly(case).values())
        return [
            f"**{case['goal']['outcome']}**: {planned} min planned, **{case['free']} min free**",
            "The plan: " + "; ".join(map(spec_line, case["weekly"])),
        ]
