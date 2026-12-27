/**
 * A goal's numbers on the device (P3-03, D-094, D-098c, D-101): fit, planned and done
 * hours, and the weekly status line, from Dexie, so the plan screen works offline.
 *
 * The laptop computes the same numbers in SQL (`backend/app/stats/goals.py`, which explains
 * the rules). Both pass `goalStats.cases.json`. Change the Python first, then this, in the
 * same order of operations, so the two round alike.
 */

import { type DayKey, addDays, dayKey, daysBetween, startOfDay, startOfWeek } from "./dates";
import { type SparkDB, type SyncRow, getDB, getMeta } from "./db";
import type { components } from "./api-types";
import { type Scheduled, occurrenceOf, occurrencesOn } from "./recurrence";

type Meta = Record<string, unknown>;

interface Target {
  value: number;
  per: "day" | "week";
  direction?: "at_least" | "at_most";
}

/** One target's part of the week (P3-09's "Planned and done"); the totals are their sums. */
export interface WeekItem {
  target_id: string;
  title: string;
  kind: "action" | "once" | "metric";
  planned_minutes: number;
  done_minutes: number;
  things: number;
  things_done: number;
}

export interface WeekStats {
  week_number: number | null;
  weeks: number;
  days: number;
  planned_minutes: number;
  done_minutes: number;
  things: number;
  things_done: number;
  line: string | null;
  items: WeekItem[];
}

export interface Fit {
  planned_minutes: number;
  goal_minutes: number;
  over_minutes: number;
  all_goals_minutes: number;
  week_minutes: number | null;
  all_goals_over_minutes: number | null;
  busy_minutes: number;
}

/** The `meta` key caching the hours a week for all goals (lib/settings.ts). */
export const GOAL_WEEK_MINUTES_KEY = "goal_week_minutes";
/** The `meta` key caching the free window for goals (lib/settings.ts; P3-11, D-098d). */
export const GOAL_FREE_WINDOW_KEY = "goal_free_window";

export type FreeWindow = components["schemas"]["FreeWindow"];

export const roundHalfUp = (x: number) => Math.floor(x + 0.5);

const metaOf = (row: SyncRow): Meta => (row.metadata as Meta | null | undefined) ?? {};
const atLeast = (m: Meta) => ((m.target as Target).direction ?? "at_least") === "at_least";

// ---------------------------------------------------------------- pure parts

/** A plan's hours a week, in minutes: its recurring actions and `at_least` metric targets. */
export function planMinutes(targets: Meta[]): number {
  let total = 0;
  for (const m of targets) {
    if (m.kind === "action" || (m.kind === "metric" && atLeast(m))) total += m.est_minutes as number;
  }
  return total;
}

/** The week's days the goal was running: from its start, through a pause or finish. */
export function countedDays(goal: Meta, weekStart: DayKey): DayKey[] {
  const first = goal.starts_on as string | null | undefined;
  if (first == null) return [];
  const ends = (["paused_at", "finished_at"] as const)
    .map((k) => goal[k] as string | null | undefined)
    .filter((v): v is string => !!v)
    .map((v) => dayKey(v))
    .sort();
  const last = ends[0];
  const days: DayKey[] = [];
  for (let n = 0; n < 7; n++) {
    const d = addDays(weekStart, n);
    if (d >= first && (last === undefined || d <= last)) days.push(d);
  }
  return days;
}

export function weekNumber(goal: Meta, weekStart: DayKey): number | null {
  const first = goal.starts_on as string | null | undefined;
  if (first == null) return null;
  const n = Math.floor(daysBetween(startOfWeek(first), weekStart) / 7) + 1;
  return n >= 1 ? n : null;
}

/** "Week 2 of 13 · 3 of 5 this week" (SCREENS §10.1); null before the plan starts. */
export function statusLine(stats: Pick<WeekStats, "week_number" | "weeks" | "things" | "things_done">): string | null {
  const n = stats.week_number;
  if (n === null) return null;
  let line = n <= stats.weeks ? `Week ${n} of ${stats.weeks}` : `Week ${n}`;
  if (stats.things) line += ` · ${stats.things_done} of ${stats.things} this week`;
  return line;
}

function metricWeek(
  m: Meta,
  metricType: string,
  days: DayKey[],
  values: Map<DayKey, number>,
): [number, number, number, number] {
  const n = days.length;
  const planned = roundHalfUp(((m.est_minutes as number) * n) / 7);
  const target = m.target as Target;
  const value = target.value;
  const logged = days.filter((d) => values.has(d)).map((d) => values.get(d)!);
  let things: number;
  let met: number;
  let achieved: number;
  if (target.per === "day") {
    things = n;
    met = logged.filter((v) => v >= value).length;
    achieved =
      metricType === "duration"
        ? logged.reduce((s, v) => s + Math.min(v, value), 0) / 60
        : (planned * logged.reduce((s, v) => s + Math.min(1, v / value), 0)) / n;
  } else {
    things = 1;
    const scaled = (value * n) / 7;
    const total = logged.reduce((s, v) => s + v, 0);
    met = total >= scaled ? 1 : 0;
    achieved = metricType === "duration" ? Math.min(total, scaled) / 60 : planned * Math.min(1, total / scaled);
  }
  return [planned, Math.min(planned, roundHalfUp(achieved)), things, met];
}

// ---------------------------------------------------------------- reading

const live = (row: SyncRow | undefined): row is SyncRow => !!row && row.deleted_at == null;

async function goalRow(goalId: string, db: SparkDB): Promise<SyncRow> {
  const goal = await db.nodes.get(goalId);
  if (!live(goal) || goal.type !== "goal") throw new Error(`Goal ${goalId} isn't on this device`);
  return goal;
}

/** Each goal's current targets' metadata (live, of the goal's plan version). */
async function targetsOf(goals: SyncRow[], db: SparkDB): Promise<Map<string, Meta[]>> {
  const out = new Map<string, Meta[]>(goals.map((g) => [g.id, []]));
  const versions = new Map(goals.map((g) => [g.id, Number(metaOf(g).plan_version ?? 1)]));
  const rows = await db.nodes
    .where("type")
    .equals("target")
    .filter((n) => n.deleted_at == null && n.status !== "archived" && versions.has(metaOf(n).goal_id as string))
    .toArray();
  rows.sort((a, b) => a.created_at.localeCompare(b.created_at) || a.id.localeCompare(b.id));
  for (const row of rows) {
    const m = metaOf(row);
    const goalId = m.goal_id as string;
    // The node's id and title ride along for the week's items (P3-09).
    if (Number(m.plan_version ?? 0) === versions.get(goalId)) out.get(goalId)!.push({ ...m, id: row.id, title: row.title });
  }
  return out;
}

/** Each metric's value per local day: the day's latest log (ties: last updated). */
async function dayValues(metricIds: string[], days: DayKey[], db: SparkDB): Promise<Map<string, Map<DayKey, number>>> {
  const out = new Map(metricIds.map((id) => [id, new Map<DayKey, number>()]));
  if (!metricIds.length || !days.length) return out;
  const from = startOfDay(days[0]!).getTime();
  const to = startOfDay(addDays(days[days.length - 1]!, 1)).getTime();
  const logs = await db.events
    .where("metric_id")
    .anyOf(metricIds)
    .filter((e) => {
      const at = Date.parse(e.ts as string);
      const payload = e.payload as Meta | null | undefined;
      return e.kind === "metric_log" && e.deleted_at == null && payload?.status !== "proposed" && at >= from && at < to;
    })
    .toArray();
  logs.sort((a, b) => Date.parse(a.ts as string) - Date.parse(b.ts as string) || a.updated_at.localeCompare(b.updated_at));
  for (const e of logs) {
    if (e.value_num != null) out.get(e.metric_id as string)!.set(dayKey(e.ts as string), e.value_num as number); // later rows win
  }
  return out;
}

/** A goal's numbers for one week (Monday `weekStart`): planned and done, and the status line. */
export async function weekStats(goalId: string, weekStart: DayKey, db: SparkDB = getDB()): Promise<WeekStats> {
  const goal = await goalRow(goalId, db);
  const goalMeta = metaOf(goal);
  const targets = (await targetsOf([goal], db)).get(goal.id)!;
  const days = countedDays(goalMeta, weekStart);
  const stats: WeekStats = {
    week_number: weekNumber(goalMeta, weekStart),
    weeks: goalMeta.weeks as number,
    days: days.length,
    planned_minutes: 0,
    done_minutes: 0,
    things: 0,
    things_done: 0,
    line: null,
    items: [],
  };
  if (days.length) await countWeek(stats, goalMeta, targets, days, db);
  stats.line = statusLine(stats);
  return stats;
}

async function countWeek(stats: WeekStats, goalMeta: Meta, targets: Meta[], days: DayKey[], db: SparkDB): Promise<void> {
  const taskIds = targets.map((m) => m.task_id as string | null | undefined).filter((id): id is string => !!id);
  const tasks = new Map((await db.tasks.bulkGet(taskIds)).filter(live).map((t) => [t.id, t]));
  const dayList = new Set(days);
  const done = new Set(
    (
      await db.events
        .where("task_id")
        .anyOf(taskIds)
        .filter((e) => {
          const day = (e.payload as Meta | null | undefined)?.occurrence_date;
          return e.kind === "task_done" && e.deleted_at == null && typeof day === "string";
        })
        .toArray()
    ).map((e) => `${e.task_id as string}|${(e.payload as Meta).occurrence_date as string}`),
  );
  const metricIds = targets.filter((m) => m.kind === "metric" && atLeast(m)).map((m) => m.metric_id as string);
  const metrics = new Map((await db.metrics.bulkGet(metricIds)).filter(live).map((m) => [m.id, m]));
  const values = await dayValues([...metrics.keys()], days, db);

  const add = (m: Meta, planned: number, doneMinutes: number, things: number, thingsDone: number) => {
    stats.planned_minutes += planned;
    stats.done_minutes += doneMinutes;
    stats.things += things;
    stats.things_done += thingsDone;
    stats.items.push({
      target_id: m.id as string,
      title: String(m.title),
      kind: m.kind as WeekItem["kind"],
      planned_minutes: planned,
      done_minutes: doneMinutes,
      things,
      things_done: thingsDone,
    });
  };

  for (const m of targets) {
    const taskId = m.task_id as string | null | undefined;
    const task = taskId ? tasks.get(taskId) : undefined;
    if (m.kind === "action" && task) {
      // A moved day counts where it is now; a skipped one stays in its own week's number (D-114).
      const repeating = task as unknown as Scheduled;
      const occurrences = [
        ...days.flatMap((d) => occurrencesOn(repeating, d)),
        ...days.flatMap((d) => occurrenceOf(repeating, d) ?? []).filter((o) => o.skipped),
      ];
      const finished = occurrences.filter((o) => done.has(`${task.id}|${o.original}`));
      const minutes = (of: typeof occurrences) => of.reduce((sum, o) => sum + (o.minutes ?? 0), 0);
      if (occurrences.length) add(m, minutes(occurrences), minutes(finished), occurrences.length, finished.length);
    } else if (m.kind === "once" && (task || !taskId)) {
      if (task?.status === "archived") continue;
      const due = ((task?.due_date as string | null | undefined) || (m.due_date as string | null | undefined) || goalMeta.starts_on) as string;
      if (dayList.has(due)) {
        const isDone = task?.status === "done";
        const minutes = m.est_minutes as number;
        add(m, minutes, isDone ? minutes : 0, 1, isDone ? 1 : 0);
      }
    } else if (m.kind === "metric") {
      const metric = metrics.get(m.metric_id as string);
      if (metric) add(m, ...metricWeek(m, metric.type as string, days, values.get(metric.id)!));
    }
  }
}

/** Busy calendar time in the week, in minutes: timed busy events, clipped to the week.
 */
export async function busyMinutes(weekStart: DayKey, db: SparkDB = getDB()): Promise<number> {
  const start = startOfDay(weekStart).getTime();
  const end = startOfDay(addDays(weekStart, 7)).getTime();
  let ms = 0;
  for (const e of await db.calendar_events.toArray()) {
    if (e.deleted_at != null || e.busy === false || e.all_day) continue;
    const from = Date.parse(e.starts_at as string);
    const to = Date.parse(e.ends_at as string);
    if (from < end && to > start) ms += Math.min(to, end) - Math.max(from, start);
  }
  return roundHalfUp(ms / 1000 / 60);
}

/** A clock time on a local day, in milliseconds. */
function at(day: DayKey, clock: string): number {
  const [h, m] = clock.split(":").map(Number);
  const d = startOfDay(day);
  d.setHours(h!, m!);
  return d.getTime();
}

/** The week's free time for goals (P3-11, D-098d): the free window (weekdays Monday to
 * Friday, weekends Saturday and Sunday), minus the calendar's busy time inside it.
 * Overlapping events count once. */
export async function freeMinutes(weekStart: DayKey, window: FreeWindow, db: SparkDB = getDB()): Promise<number> {
  const ranges: [number, number][] = [];
  for (let offset = 0; offset < 7; offset++) {
    const day = addDays(weekStart, offset);
    const stretch = offset >= 5 ? window.weekends : window.weekdays;
    if (stretch) ranges.push([at(day, stretch.start), at(day, stretch.end)]);
  }
  if (ranges.length === 0) return 0;
  const first = ranges[0]![0];
  const last = ranges[ranges.length - 1]![1];
  const busy: [number, number][] = [];
  for (const e of await db.calendar_events.toArray()) {
    if (e.deleted_at != null || e.busy === false || e.all_day) continue;
    const from = Date.parse(e.starts_at as string);
    const to = Date.parse(e.ends_at as string);
    if (from < last && to > first) busy.push([from, to]);
  }
  busy.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  let ms = 0;
  for (const [start, end] of ranges) {
    let free = end - start;
    let cursor = start;
    for (const [from, to] of busy) {
      const lo = Math.max(from, cursor);
      const hi = Math.min(to, end);
      if (hi > lo) {
        free -= hi - lo;
        cursor = hi;
      }
    }
    ms += free;
  }
  return roundHalfUp(ms / 1000 / 60);
}

/** The hours a week for all goals, in minutes: with a free window, this week's free time;
 * without one, the typed total (D-094, D-098d), as cached from the laptop's settings. */
export async function weekTotal(weekStart: DayKey, db: SparkDB = getDB()): Promise<number | null> {
  const window = await getMeta<FreeWindow | null>(db, GOAL_FREE_WINDOW_KEY);
  if (window && (window.weekdays || window.weekends)) return freeMinutes(weekStart, window, db);
  return (await getMeta<number | null>(db, GOAL_WEEK_MINUTES_KEY)) ?? null;
}

function isRunning(m: Meta): boolean {
  return m.starts_on != null && m.paused_at == null && m.finished_at == null;
}

/** Does this goal's plan fit? Against its own hours, and with every running goal against the
 * hours a week for all goals (D-094), as cached from the laptop's settings. */
export async function goalFit(goalId: string, weekStart: DayKey, db: SparkDB = getDB()): Promise<Fit> {
  const goal = await goalRow(goalId, db);
  const others = await db.nodes
    .where("type")
    .equals("goal")
    .filter((g) => g.deleted_at == null && g.status === "active" && g.id !== goal.id && isRunning(metaOf(g)))
    .toArray();
  const targets = await targetsOf([goal, ...others], db);
  const planned = planMinutes(targets.get(goal.id)!);
  const goalMinutes = (metaOf(goal).weekly_minutes as number | undefined) ?? 0;
  const allGoals = planned + others.reduce((s, g) => s + planMinutes(targets.get(g.id)!), 0);
  const weekMinutes = await weekTotal(weekStart, db);
  return {
    planned_minutes: planned,
    goal_minutes: goalMinutes,
    over_minutes: Math.max(0, planned - goalMinutes),
    all_goals_minutes: allGoals,
    week_minutes: weekMinutes,
    all_goals_over_minutes: weekMinutes === null ? null : Math.max(0, allGoals - weekMinutes),
    busy_minutes: await busyMinutes(weekStart, db),
  };
}
