"""Goal plans (P3-02, D-098a): build, validate, start, pause, resume, finish and adjust.

A plan is a `goal` node plus `milestone` and `target` nodes (`schemas/goals.py`). The
functions here are pure: they take plain JSON (rows as dicts, dates and times as ISO
strings) and return the writes to make, as `Op`s. The device runs the same logic in
`frontend/src/lib/goals.ts` and applies the ops offline through the repository layer;
both are checked against `frontend/src/lib/goals.cases.json`, so they can't drift.

Ids of everything a plan creates are uuid5s of what it's created for, so starting twice,
or the device and the laptop making the same row, gives the same row.

Op: {"table": str, "id": str, "create": bool, "set": {column: value}}. A create carries
every column but the sync ones (id, times, origin, server_seq); an update only the columns
it changes. `metadata` is always the whole new object.
"""

import math
import uuid
from typing import Any

from pydantic import ValidationError

from app.schemas.goals import PLAN_METADATA

PLAN_NAMESPACE = uuid.UUID("b4d1e7a2-5c3f-4e8b-9a6d-1f2e3c4b5a69")

Row = dict[str, Any]
Op = dict[str, Any]
Plan = dict[str, Any]  # {"goal", "milestones", "targets", "metrics", "tasks"}

_DAYS = {"MO", "TU", "WE", "TH", "FR", "SA", "SU"}
_TAKES_TARGET = {"number", "duration"}


# ---------------------------------------------------------------- ids


def task_id_for(target_id: str) -> str:
    return str(uuid.uuid5(PLAN_NAMESPACE, f"task\n{target_id}"))


def event_id_for(goal_id: str, kind: str, version: int) -> str:
    return str(uuid.uuid5(PLAN_NAMESPACE, f"{kind}\n{goal_id}\n{version}"))


def part_of_id(src: str, dst: str) -> str:
    return str(uuid.uuid5(PLAN_NAMESPACE, f"part_of\n{src}\n{dst}"))


# ---------------------------------------------------------------- repeat rules


def rule_parts(rule: str) -> dict[str, str] | None:
    """A plan action's rule: FREQ=DAILY or WEEKLY, optional INTERVAL and (weekly) BYDAY."""
    parts: dict[str, str] = {}
    for part in rule.split(";"):
        key, sep, value = part.partition("=")
        if not sep or key in parts or key not in ("FREQ", "INTERVAL", "BYDAY"):
            return None
        parts[key] = value
    if parts.get("FREQ") not in ("DAILY", "WEEKLY"):
        return None
    interval = parts.get("INTERVAL", "1")
    if not interval.isdigit() or int(interval) < 1:
        return None
    if "BYDAY" in parts:
        days = parts["BYDAY"].split(",")
        if parts["FREQ"] != "WEEKLY" or not set(days) <= _DAYS or len(set(days)) != len(days):
            return None
    return parts


def per_week(rule: str) -> float:
    """How many times a plan action's rule repeats in a week, on average."""
    parts = rule_parts(rule)
    if parts is None:
        raise ValueError(f"not a plan rule: {rule}")
    interval = int(parts.get("INTERVAL", "1"))
    times = 7 if parts["FREQ"] == "DAILY" else len(parts.get("BYDAY", "MO").split(","))
    return times / interval


def minutes_each(weekly: int, rule: str) -> int | None:
    """A recurring task's length from its target's minutes a week (rounded half up)."""
    each = math.floor(weekly / per_week(rule) + 0.5)
    return each or None


# ---------------------------------------------------------------- reading a plan


def _meta(row: Row) -> dict[str, Any]:
    return dict(row.get("metadata") or {})


def _live(row: Row) -> bool:
    return row.get("deleted_at") is None and row.get("status") != "archived"


def _version(plan: Plan) -> int:
    return int(_meta(plan["goal"]).get("plan_version", 1))


def current_targets(plan: Plan) -> list[Row]:
    version = _version(plan)
    return [t for t in plan["targets"] if _live(t) and _meta(t).get("plan_version") == version]


def current_milestones(plan: Plan) -> list[Row]:
    version = _version(plan)
    return [m for m in plan["milestones"] if _live(m) and _meta(m).get("plan_version") == version]


def started(plan: Plan) -> bool:
    return _meta(plan["goal"]).get("starts_on") is not None


def _running(plan: Plan) -> bool:
    meta = _meta(plan["goal"])
    return started(plan) and meta.get("paused_at") is None and meta.get("finished_at") is None


# ---------------------------------------------------------------- validation


def _valid(kind: str, metadata: dict[str, Any]) -> bool:
    try:
        PLAN_METADATA[kind].model_validate(metadata)
    except ValidationError:
        return False
    return True


def validate(plan: Plan) -> list[dict[str, str]]:
    """Problems with the plan's current version, as {"code", "id"}; empty when it's fine."""
    goal = plan["goal"]
    errors: list[dict[str, str]] = []

    def problem(code: str, row: Row) -> None:
        errors.append({"code": code, "id": str(row["id"])})

    if not _valid("goal", _meta(goal)):
        return [{"code": "goal.metadata", "id": str(goal["id"])}]
    if _meta(goal).get("draft"):  # still being talked through (P3-04): no plan yet
        return [{"code": "goal.draft", "id": str(goal["id"])}]
    version = _version(plan)
    milestones = {str(m["id"]) for m in current_milestones(plan)}
    metrics = {str(m["id"]): m for m in plan.get("metrics", []) if m.get("deleted_at") is None}
    for milestone in current_milestones(plan):
        meta = _meta(milestone)
        if not _valid("milestone", meta):
            problem("milestone.metadata", milestone)
        elif meta["goal_id"] != str(goal["id"]):
            problem("milestone.goal", milestone)
    for target in current_targets(plan):
        meta = _meta(target)
        if not _valid("target", meta):
            problem("target.metadata", target)
            continue
        if meta["goal_id"] != str(goal["id"]) or meta["plan_version"] != version:
            problem("target.goal", target)
        if meta.get("milestone_id") is not None and meta["milestone_id"] not in milestones:
            problem("target.milestone", target)
        if meta["kind"] == "action" and meta.get("rrule") is not None:
            if rule_parts(meta["rrule"]) is None:
                problem("target.rrule", target)
        if meta["kind"] == "metric":
            metric = metrics.get(meta["metric_id"])
            if metric is None or metric.get("type") not in _TAKES_TARGET:
                problem("target.metric", target)
    return errors


class PlanError(ValueError):
    def __init__(self, errors: list[dict[str, str]]) -> None:
        super().__init__(", ".join(f"{e['code']} ({e['id']})" for e in errors))
        self.errors = errors


# ---------------------------------------------------------------- building


def build(draft: Plan, *, status: str) -> list[Op]:
    """Create a plan's nodes and `part_of` links (child → goal).

    `status` is `suggested` for the laptop's proposal (P3-05) and `active` for a plan
    written by hand on a device (SCREENS §10.2); either way it hasn't started yet.
    """
    goal = draft["goal"]
    goal_id = str(goal["id"])
    ops = [_node_create(goal, "goal", status, goal.get("area_id"))]
    for kind, rows in (("milestone", draft.get("milestones", [])), ("target", draft["targets"])):
        for row in rows:
            ops.append(_node_create(row, kind, status, goal.get("area_id")))
            ops.append(_edge_create(str(row["id"]), goal_id))
    errors = validate(
        {
            "goal": ops[0]["set"] | {"id": goal_id},
            "milestones": [
                op["set"] | {"id": op["id"]} for op in ops if op["set"].get("type") == "milestone"
            ],
            "targets": [
                op["set"] | {"id": op["id"]} for op in ops if op["set"].get("type") == "target"
            ],
            "metrics": draft.get("metrics", []),
        }
    )
    if errors:
        raise PlanError(errors)
    return ops


def _node_create(row: Row, kind: str, status: str, area_id: Any) -> Op:
    return {
        "table": "nodes",
        "id": str(row["id"]),
        "create": True,
        "set": {
            "type": kind,
            "title": row["title"],
            "body": row.get("body"),
            "status": status,
            "area_id": area_id,
            "private": False,
            "source_url": None,
            "metadata": _meta(row),
        },
    }


def _edge_create(src: str, dst: str) -> Op:
    return {
        "table": "edges",
        "id": part_of_id(src, dst),
        "create": True,
        "set": {"src": src, "dst": dst, "type": "part_of", "status": "manual"},
    }


# ---------------------------------------------------------------- what a target does


def _task(plan: Plan, task_id: str) -> Row | None:
    return next((t for t in plan.get("tasks", []) if str(t["id"]) == task_id), None)


def _metric(plan: Plan, metric_id: str) -> Row | None:
    return next((m for m in plan.get("metrics", []) if str(m["id"]) == metric_id), None)


def _set(table: str, row_id: str, **values: Any) -> Op:
    return {"table": table, "id": row_id, "create": False, "set": values}


def _slot_time(plan: Plan, meta: dict[str, Any]) -> str | None:
    """The time Start gives this action's task (P3-13), as `tasks.start_time` is written."""
    if _meta(plan["goal"]).get("give_times") is False or not meta.get("start_time"):
        return None
    return f"{meta['start_time']}:00"


def _apply_target(plan: Plan, target: Row, today: str) -> tuple[list[Op], dict[str, Any]]:
    """Put a target to work: its task, or its metric's target. Returns ops and its metadata."""
    goal = plan["goal"]
    meta = _meta(target)
    ops: list[Op] = []
    if meta["kind"] in ("action", "once") and meta.get("task_id") is not None:
        linked: dict[str, Any] = {"goal_id": str(goal["id"])}  # linked, not copied
        task = _task(plan, meta["task_id"])
        undated = task is not None and task.get("due_date") is None and task.get("rrule") is None
        if meta["kind"] == "once" and undated and task is not None and task.get("status") == "open":
            # A first-week action is on Today (P3-07): an undated task gets the plan's day; a
            # date the person gave it stays.
            linked["due_date"] = meta.get("due_date") or today
        time = _slot_time(plan, meta)
        if time and task is not None and task.get("status") == "open":
            if task.get("start_time") is None:  # a time the person gave it stays
                linked["start_time"] = time
        ops.append(_set("tasks", meta["task_id"], **linked))
    elif meta["kind"] in ("action", "once"):
        task_id = task_id_for(str(target["id"]))
        recurring = meta["kind"] == "action"
        ops.append(
            {
                "table": "tasks",
                "id": task_id,
                "create": True,
                "set": {
                    "title": target["title"],
                    "notes": None,
                    "area_id": goal.get("area_id"),
                    "goal_id": str(goal["id"]),
                    "due_date": None if recurring else (meta.get("due_date") or today),
                    "starts_on": today if recurring else None,
                    "rrule": meta["rrule"] if recurring else None,
                    "est_minutes": (
                        minutes_each(meta["est_minutes"], meta["rrule"])
                        if recurring
                        else (meta["est_minutes"] or None)
                    ),
                    "start_time": _slot_time(plan, meta),
                    "status": "open",
                },
            }
        )
        meta["task_id"] = task_id
    else:
        metric = _metric(plan, meta["metric_id"])
        meta["previous_target"] = metric.get("target") if metric else None
        ops.append(_set("metrics", meta["metric_id"], target=meta["target"]))
    return ops, meta


def _hold_target(plan: Plan, target: Row) -> list[Op]:
    """Stop a target's effect (pause, finish, or dropped in an adjust)."""
    meta = _meta(target)
    if meta["kind"] == "action" and meta.get("task_id"):
        task = _task(plan, meta["task_id"])
        if task is None or task.get("status") == "open":
            return [_set("tasks", meta["task_id"], status="archived")]
    if meta["kind"] == "metric":
        return [_set("metrics", meta["metric_id"], target=meta.get("previous_target"))]
    return []


def _drop_target(plan: Plan, target: Row, *, running: bool) -> list[Op]:
    """A target an adjust leaves out: it stops, and a one-off task the plan made for it and
    that isn't done goes too (a task the person already had stays theirs)."""
    ops = _hold_target(plan, target) if running else []
    meta = _meta(target)
    task_id = meta.get("task_id")
    if meta["kind"] == "once" and task_id == task_id_for(str(target["id"])):
        task = _task(plan, task_id)
        if task is None or task.get("status") == "open":
            ops.append(_set("tasks", task_id, status="archived"))
    return ops


def _resume_target(plan: Plan, target: Row, today: str) -> tuple[list[Op], dict[str, Any]]:
    meta = _meta(target)
    if meta["kind"] in ("action", "once") and not meta.get("task_id"):
        return _apply_target(plan, target, today)  # added by an adjust while paused
    if meta["kind"] == "action" and meta.get("task_id"):
        return [_set("tasks", meta["task_id"], status="open")], meta
    if meta["kind"] == "metric":
        metric = _metric(plan, meta["metric_id"])
        meta["previous_target"] = metric.get("target") if metric else None
        return [_set("metrics", meta["metric_id"], target=meta["target"])], meta
    return [], meta


def _event(goal_id: str, kind: str, version: int, now: str) -> Op:
    return {
        "table": "events",
        "id": event_id_for(goal_id, kind, version),
        "create": True,
        "set": {
            "ts": now,
            "kind": kind,
            "node_id": goal_id,
            "metric_id": None,
            "task_id": None,
            "value_num": None,
            "value_text": None,
            "payload": {"plan_version": version},
        },
    }


# ---------------------------------------------------------------- start, pause, finish


def start(plan: Plan, *, today: str, now: str) -> list[Op]:
    """Start this plan: everything becomes active, actions become tasks, metric targets are
    set (remembering the old ones). Starting a started plan does nothing."""
    if started(plan):
        return []
    errors = validate(plan)
    if errors:
        raise PlanError(errors)
    goal = plan["goal"]
    goal_id = str(goal["id"])
    ops = [_set("nodes", goal_id, status="active", metadata=_meta(goal) | {"starts_on": today})]
    for milestone in current_milestones(plan):
        if milestone.get("status") == "suggested":
            ops.append(_set("nodes", str(milestone["id"]), status="active"))
    for target in current_targets(plan):
        effects, meta = _apply_target(plan, target, today)
        ops.append(_set("nodes", str(target["id"]), status="active", metadata=meta))
        ops += effects
    ops.append(_event(goal_id, "plan_committed", _version(plan), now))
    return ops


def pause(plan: Plan, *, now: str) -> list[Op]:
    """Pause a running goal: no reason asked (D-098f). Its recurring tasks stop and its
    metrics get their earlier targets back until it resumes."""
    if not _running(plan):
        return []
    goal = plan["goal"]
    ops = [_set("nodes", str(goal["id"]), metadata=_meta(goal) | {"paused_at": now})]
    for target in current_targets(plan):
        ops += _hold_target(plan, target)
    return ops


def resume(plan: Plan, *, today: str) -> list[Op]:
    meta = _meta(plan["goal"])
    if not started(plan) or meta.get("paused_at") is None or meta.get("finished_at") is not None:
        return []
    goal = plan["goal"]
    ops = [_set("nodes", str(goal["id"]), metadata=meta | {"paused_at": None})]
    for target in current_targets(plan):
        effects, target_meta = _resume_target(plan, target, today)
        if target_meta != _meta(target):
            ops.append(_set("nodes", str(target["id"]), metadata=target_meta))
        ops += effects
    return ops


def finish(plan: Plan, *, now: str) -> list[Op]:
    """That's done: the goal is archived, its recurring tasks stop, metrics get their earlier
    targets back. Its nodes stay, so the goal keeps its place in the graph."""
    meta = _meta(plan["goal"])
    if not started(plan) or meta.get("finished_at") is not None:
        return []
    goal = plan["goal"]
    ops = [
        _set(
            "nodes",
            str(goal["id"]),
            status="archived",
            metadata=meta | {"finished_at": now, "paused_at": None},
        )
    ]
    if meta.get("paused_at") is None:  # a paused goal already let go of them
        for target in current_targets(plan):
            ops += _hold_target(plan, target)
    return ops


# ---------------------------------------------------------------- a new version (adjust)

_EDITABLE = ("est_minutes", "rrule", "due_date", "target", "milestone_id", "full", "start_time")


def adjust(plan: Plan, targets: list[Row], *, today: str, now: str) -> list[Op]:
    """Write the plan's next version with these targets (Weekly adjust, P3-09).

    A current target left out is archived (and stops); one listed by id is kept, with its
    edits; a new id is a new target. On a running goal, changes take effect at once.
    """
    goal = plan["goal"]
    goal_id = str(goal["id"])
    version = _version(plan) + 1
    running = _running(plan)
    current = {str(t["id"]): t for t in current_targets(plan)}
    ops = [_set("nodes", goal_id, metadata=_meta(goal) | {"plan_version": version})]
    for milestone in current_milestones(plan):
        ops.append(
            _set(
                "nodes",
                str(milestone["id"]),
                metadata=_meta(milestone) | {"plan_version": version},
            )
        )
    listed = {str(t["id"]) for t in targets}
    for target_id, target in current.items():
        if target_id not in listed:
            ops.append(_set("nodes", target_id, status="archived"))
            ops += _drop_target(plan, target, running=running)
    new_rows: list[Row] = []
    for draft in targets:
        target_id = str(draft["id"])
        edits = {k: v for k, v in _meta(draft).items() if k in _EDITABLE}
        if target_id in current:
            old = current[target_id]
            meta = _meta(old) | edits | {"plan_version": version}
            if _meta(draft).get("kind", meta["kind"]) != meta["kind"]:  # kinds never change
                raise PlanError([{"code": "target.kind", "id": target_id}])
            title: str = draft.get("title") or old["title"]
            values: dict[str, Any] = {"metadata": meta}
            if title != old["title"]:
                values["title"] = title
            ops.append(_set("nodes", target_id, **values))
            if running:
                ops += _changed_effect(plan, old, title, meta)
        else:
            meta = _meta(draft) | {"goal_id": goal_id, "plan_version": version}
            row = {"id": target_id, "title": draft["title"], "metadata": meta}
            new_rows.append(row)
    check = dict(plan) | {
        "goal": goal | {"metadata": _meta(goal) | {"plan_version": version}},
        "milestones": [
            m | {"metadata": _meta(m) | {"plan_version": version}} for m in current_milestones(plan)
        ],
        "targets": [
            current[str(d["id"])]
            | {
                "metadata": _meta(current[str(d["id"])])
                | {k: v for k, v in _meta(d).items() if k in _EDITABLE}
                | {"plan_version": version}
            }
            for d in targets
            if str(d["id"]) in current
        ]
        + new_rows,
    }
    errors = validate(check)
    if errors:
        raise PlanError(errors)
    for row in new_rows:
        node = _node_create(row, "target", "active", goal.get("area_id"))
        if running:
            effects, meta = _apply_target(plan, row, today)
            node["set"]["metadata"] = meta
            ops += [node, _edge_create(row["id"], goal_id), *effects]
        else:
            ops += [node, _edge_create(row["id"], goal_id)]
    ops.append(_event(goal_id, "plan_adjusted", version, now))
    return ops


def _changed_effect(plan: Plan, old: Row, title: str, meta: dict[str, Any]) -> list[Op]:
    """Carry a kept target's edits to its task or metric."""
    before = _meta(old)
    if meta["kind"] == "metric":
        return (
            []
            if meta["target"] == before.get("target")
            else [_set("metrics", meta["metric_id"], target=meta["target"])]
        )
    task_id = meta.get("task_id")
    if task_id is None:
        return []
    values: dict[str, Any] = {}
    if title != old["title"]:
        values["title"] = title
    if (
        meta["kind"] == "action"
        and meta.get("rrule")
        and (
            meta["rrule"] != before.get("rrule") or meta["est_minutes"] != before.get("est_minutes")
        )
    ):
        values["rrule"] = meta["rrule"]
        values["est_minutes"] = minutes_each(meta["est_minutes"], meta["rrule"])
    if meta["kind"] == "once":
        if meta.get("due_date") != before.get("due_date") and meta.get("due_date"):
            values["due_date"] = meta["due_date"]
        if meta["est_minutes"] != before.get("est_minutes"):
            values["est_minutes"] = meta["est_minutes"] or None
    if meta.get("start_time") != before.get("start_time") or (
        "due_date" in values and meta.get("start_time")
    ):  # a carried one-off gets its new day's time, or none when nothing's free (P3-13)
        values["start_time"] = _slot_time(plan, meta)
    return [_set("tasks", task_id, **values)] if values else []
