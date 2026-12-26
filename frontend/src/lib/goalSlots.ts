/**
 * Real times in the week for a plan's actions (P3-13, D-109, D-113), on the device, so Start
 * works offline with the last events the laptop sent. Placement is code, never the LLM.
 *
 * `placeSlots` is the twin of `backend/app/services/goal_slots.py`, which explains the rules;
 * both pass `goalSlots.cases.json`. Change the Python first, regenerate the cases, then this.
 *
 * The rest is the device's own: what a plan asks to place (`planItems`), the plan with its slots
 * written in (`withSlots`, what Start reads), and next week's one-offs (`slotNextWeek`).
 */

import { type DayKey, addDays, dayKey, isoWeekday } from "./dates";
import { type SparkDB, getDB, getMeta } from "./db";
import { GOAL_FREE_WINDOW_KEY, type FreeWindow } from "./goalStats";
import { type Plan, type Row, currentTargets, minutesEach, taskIdFor } from "./goals";
import { type Scheduled, occurrencesOn } from "./recurrence";

type Meta = Record<string, unknown>;

/** The `meta` key caching the minutes kept free around a slot (lib/settings.ts). */
export const GOAL_GAP_KEY = "goal_gap_minutes";
export const DEFAULT_GAP = 15;

const STEP = 15;
const HORIZON = 14;
const DEFAULT_MINUTES = 30;
const DAY = 24 * 60;
const CODES = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];

export interface SlotItem {
  id: string;
  kind: "action" | "once";
  /** Each time. */
  minutes: number;
  /** An action's. */
  rrule?: string;
  /** The days a one-off may go on. */
  days?: DayKey[];
  /** "HH:MM", when the person set it. */
  start_time?: string;
}

/** Where an action goes: a time with its days, or a one-off's day. */
export interface Slot {
  start_time: string;
  rrule?: string;
  due_date?: DayKey;
}

export interface Placed {
  slots: Record<string, Slot>;
  untimed: string[];
}

export interface World {
  window: FreeWindow | null;
  gap: number;
  now: Date;
  events: Record<string, unknown>[];
  tasks: Record<string, unknown>[];
}

const minutesOf = (clock: string) => Number(clock.slice(0, 2)) * 60 + Number(clock.slice(3, 5));
const clockOf = (minutes: number) =>
  `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
/** 0 for Monday, as in the Python. */
const weekdayOf = (day: DayKey) => isoWeekday(day) - 1;
const partsOf = (rule: string) => Object.fromEntries(rule.split(";").map((p) => p.split("=", 2) as [string, string]));

function ruleDays(rule: string): number[] {
  const parts = partsOf(rule);
  if (parts.FREQ === "DAILY") return [0, 1, 2, 3, 4, 5, 6];
  return (parts.BYDAY ?? "MO").split(",").map((d) => CODES.indexOf(d)).sort((a, b) => a - b);
}

function withDays(rule: string, days: number[]): string {
  const parts = partsOf(rule);
  const sorted = [...days].sort((a, b) => a - b);
  if (parts.FREQ === "DAILY" || (parts.BYDAY && sorted.join() === ruleDays(rule).join())) return rule;
  const every = parts.INTERVAL ? `INTERVAL=${parts.INTERVAL};` : "";
  return `FREQ=WEEKLY;${every}BYDAY=${sorted.map((d) => CODES[d]).join(",")}`;
}

/** What's taken, day by day, in local minutes. */
class Board {
  private taken = new Map<DayKey, [number, number][]>();
  private loads = new Map<DayKey, number>();

  constructor(
    private window: FreeWindow | null,
    private gap: number,
  ) {}

  private add(day: DayKey, start: number, end: number) {
    const list = this.taken.get(day);
    if (list) list.push([start, end]);
    else this.taken.set(day, [[start, end]]);
  }

  take(day: DayKey, start: number, length: number, goal: boolean) {
    const end = start + length;
    this.add(day, start, Math.min(end, DAY));
    if (end > DAY) this.add(addDays(day, 1), 0, end - DAY);
    if (goal) this.loads.set(day, this.load(day) + length);
  }

  /** Goal minutes on a day, for spreading. */
  load(day: DayKey): number {
    return this.loads.get(day) ?? 0;
  }

  fits(day: DayKey, start: number, length: number): boolean {
    const stretch = weekdayOf(day) >= 5 ? this.window?.weekends : this.window?.weekdays;
    if (!stretch) return false;
    const end = start + length;
    if (start < minutesOf(stretch.start) || end > minutesOf(stretch.end)) return false;
    return (this.taken.get(day) ?? []).every(([b, e]) => b >= end + this.gap || e <= start - this.gap);
  }
}

const mod7 = (n: number) => ((n % 7) + 7) % 7;
const apart = (a: number, b: number) => Math.min(mod7(a - b), mod7(b - a));

/** Compares like Python's tuples. */
function before(a: number[], b: number[]): boolean {
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i]! < b[i]!;
  return false;
}

function placeWeekly(board: Board, item: SlotItem, days: DayKey[]): Slot | null {
  const planned = ruleDays(item.rrule!);
  const byWeekday = CODES.map((_, w) => days.filter((d) => weekdayOf(d) === w));
  let best: { moved: number; start: number; free: number[] } | null = null;
  for (let start = 0; start < DAY; start += STEP) {
    const free = byWeekday.flatMap((ds, w) => (ds.every((d) => board.fits(d, start, item.minutes)) ? [w] : []));
    if (free.length < planned.length) continue;
    const moved = planned.filter((w) => !free.includes(w)).length;
    if (!best || moved < best.moved) best = { moved, start, free };
    if (moved === 0) break;
  }
  if (!best) return null;
  const { start, free } = best;
  const chosen = planned.filter((w) => free.includes(w));
  for (const lost of planned.filter((w) => !free.includes(w))) {
    let pick = -1;
    let rank: number[] = [];
    for (const w of free.filter((f) => !chosen.includes(f))) {
      const nearest = chosen.length ? Math.min(...chosen.map((c) => apart(w, c))) : 7;
      const load = byWeekday[w]!.reduce((sum, d) => sum + board.load(d), 0);
      const mine = [-nearest, load, apart(w, lost), w];
      if (pick < 0 || before(mine, rank)) [pick, rank] = [w, mine];
    }
    chosen.push(pick);
  }
  return { start_time: clockOf(start), rrule: withDays(item.rrule!, chosen) };
}

function placeOnce(board: Board, item: SlotItem, today: DayKey, clock: number): Slot | null {
  let best: { load: number; day: DayKey; start: number } | null = null;
  for (const day of item.days!) {
    for (let start = 0; start < DAY; start += STEP) {
      if ((day === today && start < clock) || !board.fits(day, start, item.minutes)) continue;
      const load = board.load(day);
      if (!best || load < best.load || (load === best.load && day < best.day)) best = { load, day, start };
      break;
    }
  }
  return best && { start_time: clockOf(best.start), due_date: best.day };
}

/** Slots by item id, and the ids that got none, in order. */
export function placeSlots(items: SlotItem[], { window, gap, now, events, tasks }: World): Placed {
  const today = dayKey(now);
  const clock = now.getHours() * 60 + now.getMinutes() + (now.getSeconds() || now.getMilliseconds() ? 1 : 0);
  const days = Array.from({ length: HORIZON }, (_, n) => addDays(today, n));
  const board = new Board(window, gap);

  for (const e of events) {
    if (e.deleted_at || e.busy === false || e.all_day) continue;
    const starts = new Date(e.starts_at as string);
    const ends = new Date(e.ends_at as string);
    if (ends <= now) continue;
    const [first, last] = [dayKey(starts), dayKey(ends)];
    for (const day of days) {
      if (day < first || day > last) continue;
      const from = day === first ? starts.getHours() * 60 + starts.getMinutes() : 0;
      const to = day === last ? ends.getHours() * 60 + ends.getMinutes() + (ends.getSeconds() ? 1 : 0) : DAY;
      if (to > from) board.take(day, from, to - from, false);
    }
  }

  for (const t of tasks) {
    if (t.deleted_at || t.status !== "open") continue;
    const goal = t.goal_id != null;
    if (!t.rrule || !t.starts_on) {
      const length = (t.est_minutes as number | null) || DEFAULT_MINUTES;
      if (t.start_time && t.due_date) board.take(t.due_date as DayKey, minutesOf(t.start_time as string), length, goal);
      continue;
    }
    for (const day of days) {
      for (const o of occurrencesOn(t as unknown as Scheduled, day)) {
        if (o.time) board.take(day, minutesOf(o.time), o.minutes || DEFAULT_MINUTES, goal);
      }
    }
  }

  const slots: Record<string, Slot> = {};
  const keep = (item: SlotItem, slot: Slot) => {
    slots[item.id] = slot;
    const start = minutesOf(slot.start_time);
    if (item.kind === "action") {
      const on = ruleDays(slot.rrule!);
      for (const day of days) if (on.includes(weekdayOf(day))) board.take(day, start, item.minutes, true);
    } else {
      board.take(slot.due_date!, start, item.minutes, true);
    }
  };

  for (const item of items) {
    if (!item.start_time) continue;
    keep(item, {
      start_time: item.start_time,
      ...(item.kind === "action" ? { rrule: item.rrule } : { due_date: item.days![0] }),
    });
  }
  // The hardest to place go first: most sessions, then longest; one-offs fit in around them.
  // (Sorting is stable, so equal ones keep the plan's order.)
  const rest = items.filter((i) => !i.start_time);
  const weekly = rest
    .filter((i) => i.kind === "action")
    .sort((a, b) => ruleDays(b.rrule!).length - ruleDays(a.rrule!).length || b.minutes - a.minutes);
  const single = rest
    .filter((i) => i.kind === "once")
    .sort((a, b) => a.days!.length - b.days!.length || b.minutes - a.minutes);
  for (const item of weekly) {
    const slot = placeWeekly(board, item, days);
    if (slot) keep(item, slot);
  }
  for (const item of single) {
    const slot = placeOnce(board, item, today, clock);
    if (slot) keep(item, slot);
  }
  return { slots, untimed: items.filter((i) => !slots[i.id]).map((i) => i.id) };
}

// ---------------------------------------------------------------- a plan's items (device only)

const metaOf = (row: Row): Meta => ({ ...((row.metadata as Meta | null | undefined) ?? {}) });
export const givesTimes = (goal: Row) => metaOf(goal).give_times !== false;
const weekFrom = (day: DayKey) => Array.from({ length: 7 }, (_, n) => addDays(day, n));

/**
 * What a plan that hasn't started asks to place: its weekly actions and first-week one-offs.
 * Left out: a slot the person cleared, and an existing task that has its own time, repeats or
 * is done (it keeps what it has). A linked task with a date stays on that date.
 */
export function planItems(plan: Plan, today: DayKey): SlotItem[] {
  const items: SlotItem[] = [];
  for (const target of currentTargets(plan)) {
    const m = metaOf(target);
    if (m.kind === "metric" || m.no_time) continue;
    const set = typeof m.start_time === "string" ? { start_time: m.start_time } : {};
    if (m.kind === "action") {
      if (m.task_id != null || typeof m.rrule !== "string") continue;
      const minutes = minutesEach(Number(m.est_minutes ?? 0), m.rrule) ?? DEFAULT_MINUTES;
      items.push({ id: target.id, kind: "action", minutes, rrule: m.rrule, ...set });
      continue;
    }
    const minutes = Number(m.est_minutes ?? 0) || DEFAULT_MINUTES;
    const task = m.task_id ? plan.tasks?.find((t) => t.id === m.task_id) : undefined;
    if (m.task_id && (!task || task.status !== "open" || task.start_time || task.rrule)) continue;
    const own = task?.due_date as DayKey | null | undefined;
    if (own && own < today) continue; // still open from before: its date is the person's
    const day = own ?? (m.due_date as DayKey | null | undefined);
    if (day && day >= today) items.push({ id: target.id, kind: "once", minutes, days: [day], ...set });
    else items.push({ id: target.id, kind: "once", minutes, days: weekFrom(today) }); // a set day gone by counts no more
  }
  return items;
}

/** The plan with its slots in its targets, as Start takes it. A one-off's day that has gone by
 * before the plan started is dropped, so it starts on a day still to come. */
export function withSlots(plan: Plan, slots: Placed["slots"], today: DayKey): Plan {
  return {
    ...plan,
    targets: plan.targets.map((t) => {
      const m = metaOf(t);
      const slot = slots[t.id];
      if (slot) return { ...t, metadata: { ...m, ...slot } };
      if (m.start_time != null) m.start_time = null;
      if (m.kind === "once" && typeof m.due_date === "string" && m.due_date < today) m.due_date = null;
      return { ...t, metadata: m };
    }),
  };
}

// ---------------------------------------------------------------- on the device

async function worldNow(now: Date, db: SparkDB): Promise<World> {
  return {
    window: (await getMeta<FreeWindow | null>(db, GOAL_FREE_WINDOW_KEY)) ?? null,
    gap: (await getMeta<number>(db, GOAL_GAP_KEY)) ?? DEFAULT_GAP,
    now,
    events: await db.calendar_events.toArray(),
    tasks: await db.tasks.toArray(),
  };
}

export interface PlanSlots extends Placed {
  /** Give these times in my week (the plan's switch). */
  on: boolean;
  /** Whether the free window is set; without it only times set by hand are kept. */
  hasWindow: boolean;
}

/** A plan's slots, worked out from what this device last had. */
export async function planSlots(plan: Plan, now: Date = new Date(), db: SparkDB = getDB()): Promise<PlanSlots> {
  const world = await worldNow(now, db);
  const hasWindow = !!(world.window?.weekdays || world.window?.weekends);
  if (!givesTimes(plan.goal)) return { slots: {}, untimed: [], on: false, hasWindow };
  return { ...placeSlots(planItems(plan, dayKey(now)), world), on: true, hasWindow };
}

/**
 * Weekly adjust's one-offs for next week with their times: new ones, and carried ones (their
 * day changes). They go anywhere in the week that starts on their `due_date`. Everything the
 * plan keeps stays where it is, as its tasks do. A task whose time the person gave keeps it.
 */
export async function slotNextWeek(plan: Plan, targets: Row[], now: Date = new Date(), db: SparkDB = getDB()): Promise<Row[]> {
  if (!givesTimes(plan.goal)) return targets;
  const world = await worldNow(now, db);
  const current = new Map(currentTargets(plan).map((t) => [t.id, metaOf(t)]));
  const items: SlotItem[] = [];
  const moving = new Set<string>(); // carried tasks: where they were is free again
  for (const target of targets) {
    const old = current.get(target.id);
    const edits = metaOf(target);
    const m: Meta = { ...old, ...edits };
    if (m.kind !== "once" || typeof edits.due_date !== "string") continue;
    const taskId = m.task_id as string | null | undefined;
    if (taskId) {
      const task = world.tasks.find((t) => t.id === taskId);
      const mine = taskId === (await taskIdFor(target.id));
      if (!task || task.rrule || (task.start_time && !mine && m.start_time == null)) continue;
      if (!old && task.due_date) continue; // an existing task's own date stays
      moving.add(taskId);
    }
    const minutes = Number(m.est_minutes ?? 0) || DEFAULT_MINUTES;
    items.push({ id: target.id, kind: "once", minutes, days: weekFrom(edits.due_date) });
  }
  if (!items.length) return targets;
  const { slots } = placeSlots(items, { ...world, tasks: world.tasks.filter((t) => !moving.has(t.id as string)) });
  const asked = new Set(items.map((i) => i.id));
  return targets.map((t) => {
    if (!asked.has(t.id)) return t;
    const slot = slots[t.id];
    const had = current.get(t.id)?.start_time != null;
    return { ...t, metadata: { ...metaOf(t), ...(slot ?? (had ? { start_time: null } : {})) } };
  });
}
