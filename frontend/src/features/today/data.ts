/**
 * Today's data, built from the device's store (SCREENS.md §2, P1-15). Nothing here calls
 * the laptop: trackers, tasks and logs are read from Dexie and every write goes through
 * the repository (row + outbox in one transaction), so Today works fully offline.
 *
 * `buildToday` is pure (rows in, view out) so the rules are easy to test; `useToday`
 * feeds it live rows. Writes return an Undo function for the toast (D-018, D-036).
 */

import { useLiveQuery } from "dexie-react-hooks";

import { type CalendarDay, type CalendarEventRow, calendarRows, eventsOn } from "../../lib/calendarDay";
import { type DayKey, dayKey, middayOf } from "../../lib/dates";
import { getDB, type SyncRow } from "../../lib/db";
import { type Occurrence, nextOccurrence, occurrencesOn } from "../../lib/recurrence";
import { create, remove, update } from "../../lib/repo";
import { areaXp } from "../../lib/history";
import { consistencyCaption, dueOn, levelLabel } from "../../lib/stats";
import type { Area, Event, Metric, Task, Tracker } from "../../lib/types";
import { bySortOrder } from "../track/data";

/** D-026: the first six trackers due today are panels; the rest wait under "Log more". */
export const MAX_PANELS = 6;

export interface Rows {
  areas: Area[];
  trackers: Tracker[];
  metrics: Metric[];
  tasks: Task[];
  events: Event[];
  /** Google Calendar events the laptop read (P3-11); none until it's connected. */
  calendar?: CalendarEventRow[];
}

export interface TodayTracker extends Tracker {
  area: Area;
  /** Active metrics, in builder order. */
  metrics: Metric[];
  /** The day's log for each metric, by metric id. */
  logs: Record<string, Event>;
  /** Each metric's most recent number before the day: where a stepper starts. */
  lastValues: Record<string, number>;
  /** "3 days this week · best run 12 · Level 4", or "". */
  caption: string;
}

export interface PathItem {
  task: Task;
  /** For a repeating task, the occurrence this row stands for: its original day. */
  occurrence: DayKey | null;
  /** That occurrence as it is on this day, moved or not (P3-14). */
  at?: Occurrence;
  done: boolean;
  /** The task's area name, for the caption under it. */
  areaName: string | null;
}

export interface TodayView {
  day: DayKey;
  /** Any active tracker at all (the first-run empty state is for none). */
  hasTrackers: boolean;
  panels: TodayTracker[];
  more: TodayTracker[];
  path: PathItem[];
  stillOpen: PathItem[];
  upcoming: { task: Task; day: DayKey } | null;
  /** The day's calendar events, read only (P3-11). */
  calendar: CalendarDay;
}

const live = <T extends { deleted_at: string | null }>(row: T) => !row.deleted_at;
const active = <T extends { archived_at: string | null }>(row: T) => !row.archived_at;
const byCreated = (a: { created_at: string }, b: { created_at: string }) => a.created_at.localeCompare(b.created_at);
const latest = (a: Event, b: Event) => Date.parse(a.ts) - Date.parse(b.ts) || a.updated_at.localeCompare(b.updated_at);

/** A metric log that counts: live and not a Phase 2 proposal waiting for a yes. */
const isLog = (e: Event) => e.kind === "metric_log" && live(e) && e.payload?.status !== "proposed";

export interface BuildOptions {
  /** The real today, for "this week" and the upcoming line. Defaults to `day`. */
  today?: DayKey;
  /** Earlier tasks completed during this visit stay in place, done (§2.3: no reflow). */
  keepInPlace?: ReadonlySet<string>;
}

export function buildToday(rows: Rows, day: DayKey, options: BuildOptions = {}): TodayView {
  const today = options.today ?? day;
  const keep = options.keepInPlace ?? new Set<string>();
  const areas = rows.areas.filter((a) => live(a) && active(a)).sort(bySortOrder);
  const trackers = rows.trackers.filter(live);
  const metrics = rows.metrics.filter(live);
  const metricById = new Map(metrics.map((m) => [m.id, m]));
  const trackerById = new Map(trackers.map((t) => [t.id, t]));
  const events = rows.events.filter(live);

  // ---------------------------------------------------------------- trackers and logs

  // Logged days per tracker. Every version of a metric counts: a type change doesn't
  // erase history (D-005).
  const loggedDays = new Map<string, Set<DayKey>>();
  const dayLogs = new Map<string, Event>();
  const lastBefore = new Map<string, Event>();
  for (const event of events) {
    if (!isLog(event) || !event.metric_id) continue;
    const tracker = trackerById.get(metricById.get(event.metric_id)?.tracker_id ?? "");
    if (!tracker) continue;
    const key = dayKey(event.ts);
    let days = loggedDays.get(tracker.id);
    if (!days) loggedDays.set(tracker.id, (days = new Set()));
    days.add(key);
    const into = key === day ? dayLogs : key < day && event.value_num !== null ? lastBefore : null;
    const current = into?.get(event.metric_id);
    if (into && (!current || latest(current, event) < 0)) into.set(event.metric_id, event);
  }

  const ordered: TodayTracker[] = areas.flatMap((area) => {
    // One XP rule for Today and metric history (lib/history.ts).
    const level = levelLabel(area.gamified, areaXp(rows, area.id));
    return trackers
      .filter((t) => t.area_id === area.id && active(t))
      .sort(bySortOrder)
      .map((tracker) => {
        const own = metrics.filter((m) => m.tracker_id === tracker.id && active(m)).sort(bySortOrder);
        const logs: Record<string, Event> = {};
        const lastValues: Record<string, number> = {};
        for (const m of own) {
          const log = dayLogs.get(m.id);
          if (log) logs[m.id] = log;
          const last = lastBefore.get(m.id)?.value_num;
          if (last !== undefined && last !== null) lastValues[m.id] = last;
        }
        const consistency = consistencyCaption(loggedDays.get(tracker.id) ?? new Set(), tracker, today);
        return { ...tracker, area, metrics: own, logs, lastValues, caption: [consistency, level].filter(Boolean).join(" · ") };
      })
      .filter((t) => t.metrics.length > 0);
  });
  const due = ordered.filter((t) => dueOn(t, day));
  const panels = due.slice(0, MAX_PANELS);
  const more = [...due.slice(MAX_PANELS), ...ordered.filter((t) => !dueOn(t, day))];

  // ---------------------------------------------------------------- tasks (tasks.py `tasks_for_day`)

  const tasks = rows.tasks.filter(live).sort(byCreated);
  const areaName = (task: Task) => areas.find((a) => a.id === task.area_id)?.name ?? null;
  const item = (task: Task, occurrence: DayKey | null, done: boolean): PathItem => ({
    task,
    occurrence,
    done,
    areaName: areaName(task),
  });
  const doneOn = new Set(
    events.filter((e) => e.kind === "task_done").map((e) => `${e.task_id}|${(e.payload?.occurrence_date as string | undefined) ?? ""}`),
  );
  const path: PathItem[] = tasks.flatMap((task) => {
    if (!task.rrule) return task.due_date === day && task.status !== "archived" ? [item(task, null, task.status === "done")] : [];
    if (task.status !== "open") return [];
    return occurrencesOn(task, day).map((at) => ({ ...item(task, at.original, doneOn.has(`${task.id}|${at.original}`)), at }));
  });

  const isToday = day === today;
  const stillOpen: PathItem[] = isToday
    ? tasks
        .filter(
          (t) =>
            !t.rrule && !!t.due_date && t.due_date < day && (t.status === "open" || (keep.has(t.id) && t.status === "done")),
        )
        .sort((a, b) => a.due_date!.localeCompare(b.due_date!) || byCreated(a, b))
        .map((task) => item(task, null, task.status === "done"))
    : [];

  let upcoming: TodayView["upcoming"] = null;
  if (isToday) {
    const shown = new Set(path.map((p) => p.task.id));
    for (const task of tasks) {
      if (!task.rrule || task.status !== "open" || shown.has(task.id)) continue;
      const next = nextOccurrence(task, day);
      if (next && (!upcoming || next < upcoming.day)) upcoming = { task, day: next };
    }
  }

  const calendar = eventsOn(rows.calendar ?? [], day);
  return { day, hasTrackers: ordered.length > 0, panels, more, path, stillOpen, upcoming, calendar };
}

async function loadRows(): Promise<Rows> {
  const db = getDB();
  const [areas, trackers, metrics, tasks, events, calendar] = await Promise.all([
    db.areas.toArray(),
    db.trackers.toArray(),
    db.metrics.toArray(),
    db.tasks.toArray(),
    db.events.where("kind").anyOf("metric_log", "task_done").toArray(),
    calendarRows(db),
  ]);
  return { areas, trackers, metrics, tasks, events, calendar } as unknown as Rows;
}

/** Today's view, live: re-renders whenever anything it shows changes on the device. */
export function useToday(day: DayKey, options: BuildOptions): TodayView | undefined {
  const { today, keepInPlace } = options;
  return useLiveQuery(
    async () => buildToday(await loadRows(), day, { today, keepInPlace }),
    [day, today, keepInPlace],
  );
}

/** Each tracker's caption, exactly as Today shows it, for Track's link to history. */
export function useTrackerCaptions(): Map<string, string> | undefined {
  return useLiveQuery(async () => {
    const view = buildToday(await loadRows(), dayKey());
    return new Map([...view.panels, ...view.more].map((t) => [t.id, t.caption]));
  });
}

// ---------------------------------------------------------------- writes

export type Undo = () => Promise<void>;

/** When a log for `day` happened: now for today, midday for an earlier day (backdating). */
export function timestampFor(day: DayKey, now: Date = new Date()): string {
  return (dayKey(now) === day ? now : middayOf(day)).toISOString();
}

export interface LogValue {
  value_num?: number | null;
  value_text?: string | null;
}

/**
 * Save a metric's value for a day: one log per metric per day, edited in place when the
 * value changes (DATA_MODEL: a correction is an edit), tombstoned when it's cleared.
 * `logId` is the day's log if there is one; the row is re-read here, so quick successive
 * saves never create a second log. Returns the id of the log that now holds the value.
 */
export async function saveLog(metricId: string, day: DayKey, logId: string | null, value: LogValue | null): Promise<string | null> {
  const fields = { value_num: value?.value_num ?? null, value_text: value?.value_text ?? null };
  const current = logId ? await getDB().events.get(logId) : undefined;
  if (current) {
    if (value !== null) await update("events", current.id, { ...fields, deleted_at: null });
    else if (!current.deleted_at) await remove("events", current.id);
    return current.id;
  }
  if (value === null) return null;
  const row = await create("events", {
    ts: timestampFor(day),
    kind: "metric_log",
    metric_id: metricId,
    task_id: null,
    node_id: null,
    payload: {},
    ...fields,
  });
  return row.id;
}

/** Undo for a log edit: put back how it was before (`before`), or clear a log that wasn't there. */
export async function restoreLog(before: Event | null, logId: string | null): Promise<void> {
  if (before) {
    await update("events", before.id, {
      value_num: before.value_num,
      value_text: before.value_text,
      deleted_at: before.deleted_at,
    });
  } else if (logId && (await getDB().events.get(logId))?.deleted_at === null) {
    await remove("events", logId);
  }
}

/** Complete a task (or one occurrence of a repeating task) for `day` (D-042). */
export async function completeTask(item: PathItem, day: DayKey): Promise<Undo> {
  const db = getDB();
  const { task, occurrence } = item;
  let event: SyncRow | undefined;
  await db.transaction("rw", [db.events, db.tasks, db.outbox, db.meta], async () => {
    event = await create("events", {
      ts: timestampFor(day),
      kind: "task_done",
      task_id: task.id,
      metric_id: null,
      node_id: null,
      value_num: null,
      value_text: null,
      payload: occurrence ? { occurrence_date: occurrence } : {},
    });
    if (!task.rrule) await update("tasks", task.id, { status: "done" });
  });
  return async () => {
    await db.transaction("rw", [db.events, db.tasks, db.outbox, db.meta], async () => {
      await remove("events", event!.id);
      if (!task.rrule) await update("tasks", task.id, { status: "open" });
    });
  };
}

/** Reopen a done task: tombstone its completion and, for a one-off task, set it open. */
export async function reopenTask(item: PathItem): Promise<void> {
  const db = getDB();
  const { task, occurrence } = item;
  await db.transaction("rw", [db.events, db.tasks, db.outbox, db.meta], async () => {
    const done = await db.events
      .where("task_id")
      .equals(task.id)
      .filter((e) => !e.deleted_at && e.kind === "task_done" && (!occurrence || (e.payload as Event["payload"])?.occurrence_date === occurrence))
      .toArray();
    for (const e of done) await remove("events", e.id);
    if (!task.rrule) await update("tasks", task.id, { status: "open" });
  });
}

/** The dock's quick log: raw text, saved straight away (SCREENS §2.5). */
export async function quickLog(text: string): Promise<Undo | null> {
  const value = text.trim().slice(0, 5000);
  if (!value) return null;
  const row = await create("events", {
    ts: new Date().toISOString(),
    kind: "quick_log",
    metric_id: null,
    task_id: null,
    node_id: null,
    value_num: null,
    value_text: value,
    payload: {},
  });
  return async () => void (await remove("events", row.id));
}
