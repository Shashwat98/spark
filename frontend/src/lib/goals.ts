/**
 * Goal plans on the device (P3-02, D-098a): build, validate, start, pause, resume, finish
 * and adjust, offline.
 *
 * The plan engine is the twin of `backend/app/services/goals.py`: pure functions over plain
 * rows that return the writes to make (`Op`s). Both are checked against
 * `goals.cases.json` (written by `backend/scripts/goal_cases.py`), so a change here needs
 * the same change there. The device applies the ops in one transaction through the
 * repository (`applyOps`), so a plan starts whole or not at all, and the laptop checks the
 * result when it syncs.
 *
 * Ids of everything a plan creates are uuid5s of what it's created for, so starting twice,
 * or the device and the laptop making the same row, gives the same row.
 */

import { type Colour, isColour } from "./colours";
import { dayKey } from "./dates";
import { type SparkDB, type SyncRow, type SyncTable, getDB } from "./db";
import { planSlots, slotNextWeek, withSlots } from "./goalSlots";
import { applyOps } from "./repo";
import { uuidv5 } from "./wikilinks";

export const PLAN_NAMESPACE = "b4d1e7a2-5c3f-4e8b-9a6d-1f2e3c4b5a69";

export type Row = Record<string, unknown> & { id: string };
type Meta = Record<string, unknown>;

export interface Op {
  table: SyncTable;
  id: string;
  /** A create carries every column but the sync ones; an update only what it changes. */
  create: boolean;
  set: Record<string, unknown>;
}

export interface Plan {
  goal: Row;
  milestones: Row[];
  targets: Row[];
  metrics?: Row[];
  tasks?: Row[];
}

export interface PlanProblem {
  code: string;
  id: string;
}

export class PlanError extends Error {
  constructor(readonly errors: PlanProblem[]) {
    super(errors.map((e) => `${e.code} (${e.id})`).join(", "));
  }
}

// ---------------------------------------------------------------- ids

export const taskIdFor = (targetId: string) => uuidv5(`task\n${targetId}`, PLAN_NAMESPACE);
export const eventIdFor = (goalId: string, kind: string, version: number) =>
  uuidv5(`${kind}\n${goalId}\n${version}`, PLAN_NAMESPACE);
export const partOfId = (src: string, dst: string) => uuidv5(`part_of\n${src}\n${dst}`, PLAN_NAMESPACE);

// ---------------------------------------------------------------- repeat rules

const DAYS = new Set(["MO", "TU", "WE", "TH", "FR", "SA", "SU"]);

/** A plan action's rule: FREQ=DAILY or WEEKLY, optional INTERVAL and (weekly) BYDAY. */
export function ruleParts(rule: string): Record<string, string> | null {
  const parts: Record<string, string> = {};
  for (const part of rule.split(";")) {
    const at = part.indexOf("=");
    if (at < 0) return null;
    const key = part.slice(0, at);
    if (key in parts || !["FREQ", "INTERVAL", "BYDAY"].includes(key)) return null;
    parts[key] = part.slice(at + 1);
  }
  if (parts.FREQ !== "DAILY" && parts.FREQ !== "WEEKLY") return null;
  const interval = parts.INTERVAL ?? "1";
  if (!/^\d+$/.test(interval) || Number(interval) < 1) return null;
  if ("BYDAY" in parts) {
    const days = parts.BYDAY!.split(",");
    if (parts.FREQ !== "WEEKLY" || !days.every((d) => DAYS.has(d)) || new Set(days).size !== days.length) {
      return null;
    }
  }
  return parts;
}

/** How many times a plan action's rule repeats in a week, on average. */
export function perWeek(rule: string): number {
  const parts = ruleParts(rule);
  if (!parts) throw new Error(`not a plan rule: ${rule}`);
  const interval = Number(parts.INTERVAL ?? "1");
  const times = parts.FREQ === "DAILY" ? 7 : (parts.BYDAY ?? "MO").split(",").length;
  return times / interval;
}

/** A recurring task's length from its target's minutes a week (rounded half up). */
export function minutesEach(weekly: number, rule: string): number | null {
  return Math.floor(weekly / perWeek(rule) + 0.5) || null;
}

// ---------------------------------------------------------------- reading a plan

const meta = (row: Row): Meta => ({ ...((row.metadata as Meta | null | undefined) ?? {}) });
const live = (row: Row) => row.deleted_at == null && row.status !== "archived";
const versionOf = (plan: Plan) => Number(meta(plan.goal).plan_version ?? 1);

export function currentTargets(plan: Plan): Row[] {
  const v = versionOf(plan);
  return plan.targets.filter((t) => live(t) && meta(t).plan_version === v);
}

export function currentMilestones(plan: Plan): Row[] {
  const v = versionOf(plan);
  return plan.milestones.filter((m) => live(m) && meta(m).plan_version === v);
}

export const started = (plan: Plan) => meta(plan.goal).starts_on != null;

function running(plan: Plan): boolean {
  const m = meta(plan.goal);
  return started(plan) && m.paused_at == null && m.finished_at == null;
}

// ---------------------------------------------------------------- metadata checks (schemas/goals.py)

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const isUuid = (v: unknown) => typeof v === "string" && UUID.test(v);
const isDate = (v: unknown) =>
  typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v) && !Number.isNaN(Date.parse(`${v}T00:00:00Z`));
const isTime = (v: unknown) => typeof v === "string" && !Number.isNaN(Date.parse(v));
const isClock = (v: unknown) => typeof v === "string" && /^([01]\d|2[0-3]):[0-5]\d$/.test(v);
const isInt = (v: unknown, min: number, max = Number.MAX_SAFE_INTEGER) =>
  typeof v === "number" && Number.isInteger(v) && v >= min && v <= max;
const isText = (v: unknown) => typeof v === "string" && v.trim().length >= 1 && v.trim().length <= 500;
const optional = (v: unknown, check: (v: unknown) => boolean) => v == null || check(v);
const MINUTES = 7 * 24 * 60;
const GOAL_FIELDS = new Set(["outcome", "why", "weeks", "weekly_minutes", "area"]);

function isTarget(v: unknown): boolean {
  if (typeof v !== "object" || v === null || Array.isArray(v)) return false;
  const t = v as Meta;
  if (!Object.keys(t).every((k) => ["value", "per", "direction"].includes(k))) return false;
  return (
    typeof t.value === "number" &&
    t.value > 0 &&
    (t.per === "day" || t.per === "week") &&
    optional(t.direction, (d) => d === "at_least" || d === "at_most")
  );
}

const CLARIFY_ASKS = new Set(["outcome", "timeframe", "why", "weekly_hours", "week_total"]);
export const MAX_QUESTIONS = 6;
const strip = (v: unknown) => (typeof v === "string" ? v.trim() : v);
const textBetween = (v: unknown, min: number, max: number) =>
  typeof v === "string" && strip(v)!.toString().length >= min && strip(v)!.toString().length <= max;

function turnValid(t: unknown): boolean {
  if (!t || typeof t !== "object" || Array.isArray(t)) return false;
  const turn = t as Meta;
  return (
    textBetween(turn.question, 5, 220) &&
    CLARIFY_ASKS.has(turn.asks as string) &&
    optional(turn.replies, (r) => Array.isArray(r) && r.length <= 4 && r.every((x) => textBetween(x, 1, 40))) &&
    optional(turn.answer, (a) => textBetween(a, 0, 1000))
  );
}

/** The goal conversation on a draft goal (schemas/goals.py `Clarify`). */
function clarifyValid(c: unknown): boolean {
  if (!c || typeof c !== "object" || Array.isArray(c)) return false;
  const clarify = c as Meta;
  return (
    optional(clarify.turns, (t) => Array.isArray(t) && t.length <= MAX_QUESTIONS && t.every(turnValid)) &&
    optional(clarify.done, (d) => typeof d === "boolean")
  );
}

/** A goal's metadata (schemas/goals.py `GoalMeta`). A draft may lack its outcome, weeks and
 * hours while it's being talked through, but can't have started. */
export function goalValid(m: Meta): boolean {
  const draft = m.draft === true;
  return (
    optional(m.draft, (d) => typeof d === "boolean") &&
    optional(m.clarify, clarifyValid) &&
    (draft ? optional(m.outcome, isText) : isText(m.outcome)) &&
    optional(m.why, isText) &&
    (draft ? optional(m.weeks, (v) => isInt(v, 1, 104)) : isInt(m.weeks, 1, 104)) &&
    (draft ? optional(m.weekly_minutes, (v) => isInt(v, 0, MINUTES)) : isInt(m.weekly_minutes, 0, MINUTES)) &&
    optional(m.plan_version, (v) => isInt(v, 1)) &&
    optional(m.starts_on, isDate) &&
    !(draft && m.starts_on != null) &&
    optional(m.paused_at, isTime) &&
    optional(m.finished_at, isTime) &&
    (m.give_times === undefined || typeof m.give_times === "boolean") &&
    optional(m.colour, isColour) &&
    optional(m.assumed, (a) => Array.isArray(a) && a.every((f) => GOAL_FIELDS.has(f as string))) &&
    !(m.finished_at != null && m.paused_at != null)
  );
}

function milestoneValid(m: Meta): boolean {
  return (
    isUuid(m.goal_id) &&
    isInt(m.plan_version, 1) &&
    isDate(m.period_start) &&
    isDate(m.period_end) &&
    (m.period_end as string) >= (m.period_start as string) &&
    optional(m.est_minutes, (v) => isInt(v, 0, MINUTES))
  );
}

/** A weekly target's shape before a lighter week (P3-09): `FullShape` in schemas/goals.py. */
function isFull(v: unknown): boolean {
  if (typeof v !== "object" || v === null || Array.isArray(v)) return false;
  const f = v as Meta;
  return (
    Object.keys(f).every((k) => ["est_minutes", "rrule", "target"].includes(k)) &&
    isInt(f.est_minutes, 0, MINUTES) &&
    optional(f.rrule, (r) => typeof r === "string") &&
    optional(f.target, isTarget)
  );
}

function targetValid(m: Meta): boolean {
  const kind = m.kind;
  const shape =
    isUuid(m.goal_id) &&
    optional(m.milestone_id, isUuid) &&
    isInt(m.plan_version, 1) &&
    (kind === "action" || kind === "once" || kind === "metric") &&
    isInt(m.est_minutes, 0, MINUTES) &&
    optional(m.rrule, (v) => typeof v === "string") &&
    optional(m.due_date, isDate) &&
    optional(m.task_id, isUuid) &&
    optional(m.metric_id, isUuid) &&
    optional(m.target, isTarget) &&
    optional(m.previous_target, isTarget) &&
    optional(m.full, isFull) &&
    optional(m.start_time, isClock) &&
    optional(m.no_time, (v) => typeof v === "boolean");
  if (!shape) return false;
  if (m.start_time != null && (kind === "metric" || m.no_time)) return false;
  if (kind === "once" && m.full != null) return false;
  if (kind !== "metric" && (m.metric_id != null || m.target != null)) return false;
  if (kind !== "once" && m.due_date != null) return false;
  if (kind === "action" && m.rrule == null && m.task_id == null) return false;
  if (kind === "once" && m.rrule != null) return false;
  if (kind === "metric" && (m.metric_id == null || m.target == null || m.rrule != null || m.task_id != null)) {
    return false;
  }
  return true;
}

// ---------------------------------------------------------------- validation

/** Problems with the plan's current version; empty when it's fine. */
export function validate(plan: Plan): PlanProblem[] {
  const goal = plan.goal;
  if (!goalValid(meta(goal))) return [{ code: "goal.metadata", id: goal.id }];
  if (meta(goal).draft) return [{ code: "goal.draft", id: goal.id }]; // still being talked through (P3-04)
  const errors: PlanProblem[] = [];
  const problem = (code: string, row: Row) => errors.push({ code, id: row.id });
  const v = versionOf(plan);
  const milestones = new Set(currentMilestones(plan).map((m) => m.id));
  const metrics = new Map((plan.metrics ?? []).filter((m) => m.deleted_at == null).map((m) => [m.id, m]));
  for (const milestone of currentMilestones(plan)) {
    const m = meta(milestone);
    if (!milestoneValid(m)) problem("milestone.metadata", milestone);
    else if (m.goal_id !== goal.id) problem("milestone.goal", milestone);
  }
  for (const target of currentTargets(plan)) {
    const m = meta(target);
    if (!targetValid(m)) {
      problem("target.metadata", target);
      continue;
    }
    if (m.goal_id !== goal.id || m.plan_version !== v) problem("target.goal", target);
    if (m.milestone_id != null && !milestones.has(m.milestone_id as string)) problem("target.milestone", target);
    if (m.kind === "action" && m.rrule != null && ruleParts(m.rrule as string) === null) {
      problem("target.rrule", target);
    }
    if (m.kind === "metric") {
      const metric = metrics.get(m.metric_id as string);
      if (!metric || !["number", "duration"].includes(metric.type as string)) problem("target.metric", target);
    }
  }
  return errors;
}

// ---------------------------------------------------------------- building

const nodeCreate = (row: Row, type: string, status: string, areaId: unknown): Op => ({
  table: "nodes",
  id: row.id,
  create: true,
  set: {
    type,
    title: row.title,
    body: row.body ?? null,
    status,
    area_id: areaId ?? null,
    private: false,
    source_url: null,
    metadata: meta(row),
  },
});

const edgeCreate = async (src: string, dst: string): Promise<Op> => ({
  table: "edges",
  id: await partOfId(src, dst),
  create: true,
  set: { src, dst, type: "part_of", status: "manual" },
});

/**
 * Create a plan's nodes and `part_of` links (child → goal). `active` for a plan written by
 * hand (SCREENS §10.2); `suggested` is the laptop's proposal (P3-05). Not started yet.
 */
export async function build(draft: Plan, status: "active" | "suggested"): Promise<Op[]> {
  const goal = draft.goal;
  const ops: Op[] = [nodeCreate(goal, "goal", status, goal.area_id)];
  for (const [type, rows] of [
    ["milestone", draft.milestones ?? []],
    ["target", draft.targets],
  ] as const) {
    for (const row of rows) {
      ops.push(nodeCreate(row, type, status, goal.area_id));
      ops.push(await edgeCreate(row.id, goal.id));
    }
  }
  const asRow = (o: Op) => ({ ...o.set, id: o.id }) as Row;
  const errors = validate({
    goal: { ...ops[0]!.set, id: goal.id },
    milestones: ops.filter((o) => o.set.type === "milestone").map(asRow),
    targets: ops.filter((o) => o.set.type === "target").map(asRow),
    metrics: draft.metrics ?? [],
  });
  if (errors.length) throw new PlanError(errors);
  return ops;
}

// ---------------------------------------------------------------- what a target does

const findTask = (plan: Plan, id: string) => (plan.tasks ?? []).find((t) => t.id === id);
const findMetric = (plan: Plan, id: string) => (plan.metrics ?? []).find((m) => m.id === id);
const set = (table: SyncTable, id: string, values: Record<string, unknown>): Op => ({
  table,
  id,
  create: false,
  set: values,
});

/** The time Start gives this action's task (P3-13), as `tasks.start_time` is written. */
function slotTime(plan: Plan, m: Meta): string | null {
  return meta(plan.goal).give_times === false || !m.start_time ? null : `${m.start_time as string}:00`;
}

async function applyTarget(plan: Plan, target: Row, today: string): Promise<[Op[], Meta]> {
  const goal = plan.goal;
  const m = meta(target);
  const ops: Op[] = [];
  if ((m.kind === "action" || m.kind === "once") && m.task_id != null) {
    const linked: Record<string, unknown> = { goal_id: goal.id }; // linked, not copied
    const task = findTask(plan, m.task_id as string);
    const undated = task !== undefined && task.due_date == null && task.rrule == null;
    if (m.kind === "once" && undated && task.status === "open") {
      // A first-week action is on Today (P3-07): an undated task gets the plan's day; a date
      // the person gave it stays.
      linked.due_date = (m.due_date as string | null | undefined) || today;
    }
    const time = slotTime(plan, m);
    // A time the person gave it stays.
    if (time && task?.status === "open" && task.start_time == null) linked.start_time = time;
    ops.push(set("tasks", m.task_id as string, linked));
  } else if (m.kind === "action" || m.kind === "once") {
    const taskId = await taskIdFor(target.id);
    const recurring = m.kind === "action";
    ops.push({
      table: "tasks",
      id: taskId,
      create: true,
      set: {
        title: target.title,
        notes: null,
        area_id: goal.area_id ?? null,
        goal_id: goal.id,
        due_date: recurring ? null : ((m.due_date as string | null | undefined) ?? today),
        starts_on: recurring ? today : null,
        rrule: recurring ? m.rrule : null,
        est_minutes: recurring
          ? minutesEach(m.est_minutes as number, m.rrule as string)
          : (m.est_minutes as number) || null,
        start_time: slotTime(plan, m),
        status: "open",
      },
    });
    m.task_id = taskId;
  } else {
    const metric = findMetric(plan, m.metric_id as string);
    m.previous_target = metric ? (metric.target ?? null) : null;
    ops.push(set("metrics", m.metric_id as string, { target: m.target }));
  }
  return [ops, m];
}

function holdTarget(plan: Plan, target: Row): Op[] {
  const m = meta(target);
  if (m.kind === "action" && m.task_id) {
    const task = findTask(plan, m.task_id as string);
    if (!task || task.status === "open") return [set("tasks", m.task_id as string, { status: "archived" })];
  }
  if (m.kind === "metric") return [set("metrics", m.metric_id as string, { target: m.previous_target ?? null })];
  return [];
}

async function dropTarget(plan: Plan, target: Row, isRunning: boolean): Promise<Op[]> {
  const ops = isRunning ? holdTarget(plan, target) : [];
  const m = meta(target);
  const taskId = m.task_id as string | null | undefined;
  if (m.kind === "once" && taskId === (await taskIdFor(target.id))) {
    const task = findTask(plan, taskId);
    if (!task || task.status === "open") ops.push(set("tasks", taskId, { status: "archived" }));
  }
  return ops;
}

async function resumeTarget(plan: Plan, target: Row, today: string): Promise<[Op[], Meta]> {
  const m = meta(target);
  if ((m.kind === "action" || m.kind === "once") && !m.task_id) return applyTarget(plan, target, today);
  if (m.kind === "action" && m.task_id) return [[set("tasks", m.task_id as string, { status: "open" })], m];
  if (m.kind === "metric") {
    const metric = findMetric(plan, m.metric_id as string);
    m.previous_target = metric ? (metric.target ?? null) : null;
    return [[set("metrics", m.metric_id as string, { target: m.target })], m];
  }
  return [[], m];
}

async function planEvent(goalId: string, kind: string, version: number, now: string): Promise<Op> {
  return {
    table: "events",
    id: await eventIdFor(goalId, kind, version),
    create: true,
    set: {
      ts: now,
      kind,
      node_id: goalId,
      metric_id: null,
      task_id: null,
      value_num: null,
      value_text: null,
      payload: { plan_version: version },
    },
  };
}

// ---------------------------------------------------------------- start, pause, finish

/** Start this plan. Starting a started plan does nothing. */
export async function start(plan: Plan, today: string, now: string): Promise<Op[]> {
  if (started(plan)) return [];
  const errors = validate(plan);
  if (errors.length) throw new PlanError(errors);
  const goal = plan.goal;
  const ops: Op[] = [set("nodes", goal.id, { status: "active", metadata: { ...meta(goal), starts_on: today } })];
  for (const milestone of currentMilestones(plan)) {
    if (milestone.status === "suggested") ops.push(set("nodes", milestone.id, { status: "active" }));
  }
  for (const target of currentTargets(plan)) {
    const [effects, m] = await applyTarget(plan, target, today);
    ops.push(set("nodes", target.id, { status: "active", metadata: m }), ...effects);
  }
  ops.push(await planEvent(goal.id, "plan_committed", versionOf(plan), now));
  return ops;
}

/** Pause a running goal; no reason asked (D-098f). */
export function pause(plan: Plan, now: string): Op[] {
  if (!running(plan)) return [];
  const ops = [set("nodes", plan.goal.id, { metadata: { ...meta(plan.goal), paused_at: now } })];
  for (const target of currentTargets(plan)) ops.push(...holdTarget(plan, target));
  return ops;
}

export async function resume(plan: Plan, today: string): Promise<Op[]> {
  const m = meta(plan.goal);
  if (!started(plan) || m.paused_at == null || m.finished_at != null) return [];
  const ops = [set("nodes", plan.goal.id, { metadata: { ...m, paused_at: null } })];
  for (const target of currentTargets(plan)) {
    const [effects, targetMeta] = await resumeTarget(plan, target, today);
    if (!sameJson(targetMeta, meta(target))) ops.push(set("nodes", target.id, { metadata: targetMeta }));
    ops.push(...effects);
  }
  return ops;
}

/** That's done: archived, recurring tasks stop, metrics get their earlier targets back. */
export function finish(plan: Plan, now: string): Op[] {
  const m = meta(plan.goal);
  if (!started(plan) || m.finished_at != null) return [];
  const ops = [
    set("nodes", plan.goal.id, { status: "archived", metadata: { ...m, finished_at: now, paused_at: null } }),
  ];
  if (m.paused_at == null) for (const target of currentTargets(plan)) ops.push(...holdTarget(plan, target));
  return ops;
}

// ---------------------------------------------------------------- a new version (adjust)

const EDITABLE = ["est_minutes", "rrule", "due_date", "target", "milestone_id", "full", "start_time"];
const editsOf = (row: Row) => Object.fromEntries(Object.entries(meta(row)).filter(([k]) => EDITABLE.includes(k)));

/** Write the plan's next version with these targets (Weekly adjust, P3-09). */
export async function adjust(plan: Plan, targets: Row[], today: string, now: string): Promise<Op[]> {
  const goal = plan.goal;
  const version = versionOf(plan) + 1;
  const isRunning = running(plan);
  const current = new Map(currentTargets(plan).map((t) => [t.id, t]));
  const ops: Op[] = [set("nodes", goal.id, { metadata: { ...meta(goal), plan_version: version } })];
  for (const milestone of currentMilestones(plan)) {
    ops.push(set("nodes", milestone.id, { metadata: { ...meta(milestone), plan_version: version } }));
  }
  const listed = new Set(targets.map((t) => t.id));
  for (const [id, target] of current) {
    if (!listed.has(id)) {
      ops.push(set("nodes", id, { status: "archived" }));
      ops.push(...(await dropTarget(plan, target, isRunning)));
    }
  }
  const newRows: Row[] = [];
  for (const draft of targets) {
    const old = current.get(draft.id);
    if (old) {
      const m: Meta = { ...meta(old), ...editsOf(draft), plan_version: version };
      if ((meta(draft).kind ?? m.kind) !== m.kind) throw new PlanError([{ code: "target.kind", id: draft.id }]);
      const title = (draft.title as string | undefined) || (old.title as string);
      const values: Record<string, unknown> = { metadata: m };
      if (title !== old.title) values.title = title;
      ops.push(set("nodes", draft.id, values));
      if (isRunning) ops.push(...changedEffect(plan, old, title, m));
    } else {
      newRows.push({ id: draft.id, title: draft.title, metadata: { ...meta(draft), goal_id: goal.id, plan_version: version } });
    }
  }
  const errors = validate({
    ...plan,
    goal: { ...goal, metadata: { ...meta(goal), plan_version: version } },
    milestones: currentMilestones(plan).map((m) => ({ ...m, metadata: { ...meta(m), plan_version: version } })),
    targets: [
      ...targets
        .filter((d) => current.has(d.id))
        .map((d) => {
          const old = current.get(d.id)!;
          return { ...old, metadata: { ...meta(old), ...editsOf(d), plan_version: version } };
        }),
      ...newRows,
    ],
  });
  if (errors.length) throw new PlanError(errors);
  for (const row of newRows) {
    const node = nodeCreate(row, "target", "active", goal.area_id);
    if (isRunning) {
      const [effects, m] = await applyTarget(plan, row, today);
      node.set.metadata = m;
      ops.push(node, await edgeCreate(row.id, goal.id), ...effects);
    } else {
      ops.push(node, await edgeCreate(row.id, goal.id));
    }
  }
  ops.push(await planEvent(goal.id, "plan_adjusted", version, now));
  return ops;
}

function changedEffect(plan: Plan, old: Row, title: string, m: Meta): Op[] {
  const before = meta(old);
  if (m.kind === "metric") {
    return sameJson(m.target, before.target) ? [] : [set("metrics", m.metric_id as string, { target: m.target })];
  }
  const taskId = m.task_id as string | null | undefined;
  if (taskId == null) return [];
  const values: Record<string, unknown> = {};
  if (title !== old.title) values.title = title;
  if (m.kind === "action" && m.rrule && (m.rrule !== before.rrule || m.est_minutes !== before.est_minutes)) {
    values.rrule = m.rrule;
    values.est_minutes = minutesEach(m.est_minutes as number, m.rrule as string);
  }
  if (m.kind === "once") {
    if (m.due_date !== before.due_date && m.due_date) values.due_date = m.due_date;
    if (m.est_minutes !== before.est_minutes) values.est_minutes = (m.est_minutes as number) || null;
  }
  // A carried one-off gets its new day's time, or none when nothing's free (P3-13).
  if ((m.start_time ?? null) !== (before.start_time ?? null) || ("due_date" in values && m.start_time)) {
    values.start_time = slotTime(plan, m);
  }
  return Object.keys(values).length ? [set("tasks", taskId, values)] : [];
}

/** Deep equality for JSON values, as Python's == on dicts. */
function sameJson(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (a == null || b == null) return a == b;
  if (typeof a !== "object" || typeof b !== "object") return false;
  if (Array.isArray(a) !== Array.isArray(b)) return false;
  const ka = Object.keys(a as object);
  const kb = Object.keys(b as object);
  return (
    ka.length === kb.length &&
    ka.every((k) => sameJson((a as Record<string, unknown>)[k], (b as Record<string, unknown>)[k]))
  );
}

// ---------------------------------------------------------------- on the device

/** A goal's plan as the device holds it: its nodes, and the metrics and tasks it touches. */
export async function loadPlan(goalId: string, db: SparkDB = getDB()): Promise<Plan> {
  const goal = await db.nodes.get(goalId);
  if (!goal || goal.deleted_at || goal.type !== "goal") throw new Error(`Goal ${goalId} isn't on this device`);
  const parts = await db.nodes
    .where("type")
    .anyOf("milestone", "target")
    .filter((n) => !n.deleted_at && (n.metadata as Meta | undefined)?.goal_id === goalId)
    .toArray();
  const byCreated = (a: SyncRow, b: SyncRow) => a.created_at.localeCompare(b.created_at) || a.id.localeCompare(b.id);
  const targets = parts.filter((n) => n.type === "target").sort(byCreated);
  const metricIds = targets.map((t) => (t.metadata as Meta).metric_id).filter((id): id is string => !!id);
  const taskIds = targets.map((t) => (t.metadata as Meta).task_id).filter((id): id is string => !!id);
  return {
    goal,
    milestones: parts.filter((n) => n.type === "milestone").sort(byCreated),
    targets,
    metrics: (await db.metrics.bulkGet(metricIds)).filter((m): m is SyncRow => !!m),
    tasks: (await db.tasks.bulkGet(taskIds)).filter((t): t is SyncRow => !!t),
  };
}

/** Save a plan written by hand (or edited before starting) on this device. */
export async function savePlan(draft: Plan, db: SparkDB = getDB()): Promise<void> {
  await applyOps(await build(draft, "active"), db);
}

// ---------------------------------------------------------------- lines by hand (P3-07)

/**
 * A line added by hand to a plan that hasn't started (SCREENS §10.2 "Write a plan yourself",
 * §10.3): a milestone or a target of the plan's current version, `active`, with its `part_of`
 * link to the goal. Device only: the laptop writes whole proposals (P3-05), never one line, so
 * this has no Python twin; the laptop still checks the row when it syncs.
 */
export async function addLine(plan: Plan, type: "milestone" | "target", row: Row): Promise<Op[]> {
  if (started(plan)) throw new PlanError([{ code: "goal.started", id: plan.goal.id }]);
  const line: Row = { ...row, metadata: { ...meta(row), goal_id: plan.goal.id, plan_version: versionOf(plan) } };
  const errors = validate(
    type === "milestone"
      ? { ...plan, milestones: [...plan.milestones, line] }
      : { ...plan, targets: [...plan.targets, line] },
  );
  if (errors.length) throw new PlanError(errors);
  return [nodeCreate(line, type, "active", plan.goal.area_id), await edgeCreate(line.id, plan.goal.id)];
}

/** Give these times in my week (P3-13): the plan's own switch, before it starts. */
export async function saveGiveTimes(goalId: string, on: boolean, db: SparkDB = getDB()): Promise<void> {
  const { goal } = await loadPlan(goalId, db);
  if (meta(goal).starts_on != null) throw new PlanError([{ code: "goal.started", id: goalId }]);
  await applyOps([set("nodes", goalId, { metadata: { ...meta(goal), give_times: on } })], db);
}

/** Take a line out of a plan that hasn't started: tombstones for it and its links. */
export async function removeLine(plan: Plan, lineId: string, db: SparkDB = getDB()): Promise<Op[]> {
  if (started(plan)) throw new PlanError([{ code: "goal.started", id: plan.goal.id }]);
  const now = new Date().toISOString();
  const edges = await db.edges.where("src").equals(lineId).filter((e) => e.deleted_at == null).toArray();
  return [set("nodes", lineId, { deleted_at: now }), ...edges.map((e) => set("edges", e.id, { deleted_at: now }))];
}

/** Bring a removed line back (Undo). */
export async function restoreLine(lineId: string, db: SparkDB = getDB()): Promise<void> {
  const node = await db.nodes.get(lineId);
  if (!node?.deleted_at) return;
  const edges = await db.edges.where("src").equals(lineId).filter((e) => e.deleted_at === node.deleted_at).toArray();
  await applyOps([set("nodes", lineId, { deleted_at: null }), ...edges.map((e) => set("edges", e.id, { deleted_at: null }))], db);
}

export interface GoalFields {
  outcome: string;
  weeks: number;
  weekly_minutes: number;
}

/**
 * The goal's outcome, weeks and hours, typed on the plan screen before it starts. Finishes a
 * draft by hand when the conversation can't run (SCREENS §10.2's laptop offline), and clears
 * the fields it sets from `assumed` (they're the person's now).
 */
export async function saveGoalFields(goalId: string, fields: GoalFields, db: SparkDB = getDB()): Promise<void> {
  const goal = await db.nodes.get(goalId);
  if (!goal || goal.deleted_at || goal.type !== "goal") throw new Error(`Goal ${goalId} isn't on this device`);
  const m = meta(goal);
  if (m.starts_on != null) throw new PlanError([{ code: "goal.started", id: goalId }]);
  const outcome = fields.outcome.trim();
  const assumed = Array.isArray(m.assumed)
    ? (m.assumed as string[]).filter((f) => !["outcome", "weeks", "weekly_minutes"].includes(f))
    : undefined;
  const metadata: Meta = { ...m, draft: false, outcome, weeks: fields.weeks, weekly_minutes: fields.weekly_minutes };
  if (assumed) metadata.assumed = assumed;
  if (!goalValid(metadata)) throw new PlanError([{ code: "goal.metadata", id: goalId }]);
  await applyOps([set("nodes", goalId, { title: outcome, metadata })], db);
}

export async function addPlanLine(goalId: string, type: "milestone" | "target", row: Row, db: SparkDB = getDB()): Promise<void> {
  await applyOps(await addLine(await loadPlan(goalId, db), type, row), db);
}

export async function removePlanLine(goalId: string, lineId: string, db: SparkDB = getDB()): Promise<void> {
  await applyOps(await removeLine(await loadPlan(goalId, db), lineId, db), db);
}

export async function startGoal(goalId: string, now: Date = new Date(), db: SparkDB = getDB()): Promise<Op[]> {
  const plan = await loadPlan(goalId, db);
  // Its actions get real times in the week first (P3-13), from what this device last had.
  const placed = started(plan) ? plan : withSlots(plan, (await planSlots(plan, now, db)).slots, dayKey(now));
  const ops = await start(placed, dayKey(now), now.toISOString());
  await applyOps(ops, db);
  return ops;
}

/** Pause a goal; returns the writes that undo it. */
export async function pauseGoal(goalId: string, now: Date = new Date(), db: SparkDB = getDB()): Promise<Op[]> {
  return applyWithUndo(pause(await loadPlan(goalId, db), now.toISOString()), db);
}

/** Resume a paused goal; returns the writes that undo it. */
export async function resumeGoal(goalId: string, now: Date = new Date(), db: SparkDB = getDB()): Promise<Op[]> {
  return applyWithUndo(await resume(await loadPlan(goalId, db), dayKey(now)), db);
}

/** Finish a goal; returns the writes that undo it (the toast's Undo, SCREENS §0). */
export async function finishGoal(goalId: string, now: Date = new Date(), db: SparkDB = getDB()): Promise<Op[]> {
  return applyWithUndo(finish(await loadPlan(goalId, db), now.toISOString()), db);
}

// ---------------------------------------------------------------- undo (P3-08)

/**
 * The writes that put back what these ops change: for each row an op updates, the values its
 * fields had before, in reverse order; a row an op creates gets a tombstone. Read before the
 * ops are applied. Device only (no Python twin): Undo is a later edit like any other, so the
 * laptop sees it as ordinary changes and last-write-wins keeps it.
 */
export async function undoOf(ops: readonly Op[], db: SparkDB = getDB()): Promise<Op[]> {
  const before = new Map<string, Record<string, unknown>>();
  const undo: Op[] = [];
  for (const op of ops) {
    const key = `${op.table}|${op.id}`;
    if (!before.has(key)) before.set(key, ((await db.table_(op.table).get(op.id)) as Record<string, unknown>) ?? {});
    const row = before.get(key)!;
    if (op.create && !("id" in row)) {
      undo.push(set(op.table, op.id, { deleted_at: new Date().toISOString() }));
    } else {
      undo.push(set(op.table, op.id, Object.fromEntries(Object.keys(op.set).map((k) => [k, row[k] ?? null]))));
    }
  }
  return undo.reverse();
}

/** Apply these ops and return their undo. */
export async function applyWithUndo(ops: readonly Op[], db: SparkDB = getDB()): Promise<Op[]> {
  if (!ops.length) return [];
  const undo = await undoOf(ops, db);
  await applyOps(ops, db);
  return undo;
}

/**
 * Delete a goal still being talked through (a draft left alone, PROGRESS_PHASE_3 follow-up 5):
 * a tombstone for it and its links. Returns the undo. A goal past its conversation isn't
 * deleted this way.
 */
export async function deleteDraftGoal(goalId: string, db: SparkDB = getDB()): Promise<Op[]> {
  const goal = await db.nodes.get(goalId);
  if (!goal || goal.deleted_at || goal.type !== "goal") throw new Error(`Goal ${goalId} isn't on this device`);
  if (meta(goal).draft !== true) throw new PlanError([{ code: "goal.not_draft", id: goalId }]);
  const now = new Date().toISOString();
  const edges = await db.edges.filter((e) => e.deleted_at == null && (e.src === goalId || e.dst === goalId)).toArray();
  return applyWithUndo(
    [set("nodes", goalId, { deleted_at: now }), ...edges.map((e) => set("edges", e.id, { deleted_at: now }))],
    db,
  );
}

/** Write the plan's next version (Weekly adjust, P3-09); returns the writes that undo it. */
export async function adjustGoal(
  goalId: string,
  targets: Row[],
  now: Date = new Date(),
  db: SparkDB = getDB(),
): Promise<Op[]> {
  const plan = await loadPlan(goalId, db);
  const placed = await slotNextWeek(plan, targets, now, db); // next week's one-offs get times (P3-13)
  return applyWithUndo(await adjust(plan, placed, dayKey(now), now.toISOString()), db);
}

/** Give a goal its colour on the calendar, or take it away (P3-14, D-114). Returns the undo. */
export async function saveGoalColour(goalId: string, colour: Colour | null, db: SparkDB = getDB()): Promise<Op[]> {
  const goal = await db.nodes.get(goalId);
  if (!goal || goal.deleted_at || goal.type !== "goal") throw new Error(`Goal ${goalId} isn't on this device`);
  return applyWithUndo([set("nodes", goalId, { metadata: { ...meta(goal), colour } })], db);
}
