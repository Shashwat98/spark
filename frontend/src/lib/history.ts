/**
 * One metric's history, computed on the device (SCREENS.md §8, P1-17). Numbers come from
 * the logs, never from a model, and the words describe without judging: no "better",
 * "worse" or "below target", and "not logged" is never a failure.
 *
 * A metric's history includes earlier versions of the same type (a rename or a settings
 * change can version it; D-005), and one value per day: the day's latest log, the same
 * rule Today uses.
 */

import { type DayKey, addDays, dayKey } from "./dates";
import { formatValue } from "./format";
import { bestRun, levelFor, xpFor } from "./stats";
import type { Area, Event, Metric, Task, Tracker } from "./types";

export type Range = 30 | 90;

export interface HistoryRows {
  areas: Area[];
  trackers: Tracker[];
  metrics: Metric[];
  events: Event[];
  tasks: Task[];
}

export interface DayValue {
  day: DayKey;
  num: number | null;
  text: string | null;
}

export interface MetricHistory {
  metric: Metric;
  tracker: Tracker;
  area: Area;
  /** The tracker's other live metrics, for "related" and the tooltip. */
  siblings: Metric[];
  /** Every day in the range, oldest first; null values where nothing was logged. */
  days: (DayValue & { logged: boolean })[];
  /** Logged days in the range. */
  logged: number;
  summary: string;
  /** "6 of the last 7 days logged · best run 12", or "". */
  caption: string;
  /** The area's level, or null when levels are off for it. */
  level: number | null;
  /** Each sibling's display value by day, for the tooltip and table. */
  siblingValues: Map<string, Map<DayKey, string>>;
}

const live = <T extends { deleted_at: string | null }>(row: T) => !row.deleted_at;
const counts = (e: Event) => e.kind === "metric_log" && live(e) && e.payload?.status !== "proposed";

/** The metric and its earlier versions of the same type: its whole history. */
export function versionChain(metric: Metric, metrics: Metric[]): string[] {
  const byId = new Map(metrics.map((m) => [m.id, m]));
  const ids = [metric.id];
  let current = metric;
  while (current.supersedes) {
    const previous = byId.get(current.supersedes);
    if (!previous || previous.type !== metric.type) break;
    ids.push(previous.id);
    current = previous;
  }
  return ids;
}

/** The latest log of each day for these metric ids. */
export function valuesByDay(events: Event[], metricIds: string[]): Map<DayKey, DayValue> {
  const ids = new Set(metricIds);
  const best = new Map<DayKey, Event>();
  for (const e of events) {
    if (!counts(e) || !e.metric_id || !ids.has(e.metric_id)) continue;
    const day = dayKey(e.ts);
    const current = best.get(day);
    if (!current || Date.parse(e.ts) > Date.parse(current.ts) || (e.ts === current.ts && e.updated_at > current.updated_at)) {
      best.set(day, e);
    }
  }
  return new Map([...best].map(([day, e]) => [day, { day, num: e.value_num, text: e.value_text }]));
}

// ---------------------------------------------------------------- words

/** "7½ h", "45 min", "1 h 15 min", "3 of 5", "Yes", "Home-cooked". */
export function displayValue(metric: Pick<Metric, "type" | "unit">, value: Pick<DayValue, "num" | "text">): string {
  switch (metric.type) {
    case "number":
      return value.num === null ? "" : [formatValue(value.num), metric.unit].filter(Boolean).join(" ");
    case "duration":
      return value.num === null ? "" : minutesText(Math.round(value.num / 60));
    case "scale":
      return value.num === null ? "" : `${value.num} of 5`;
    case "boolean":
      return value.num === null ? "" : value.num === 1 ? "Yes" : "Not today";
    default:
      return value.text ?? "";
  }
}

export function minutesText(minutes: number): string {
  if (minutes < 60) return `${minutes} min`;
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}

/** A percentile (linear interpolation) of sorted numbers. */
export function percentile(sorted: number[], p: number): number {
  if (sorted.length === 0) return NaN;
  const at = (sorted.length - 1) * p;
  const lo = Math.floor(at);
  const hi = Math.ceil(at);
  return sorted[lo]! + (sorted[hi]! - sorted[lo]!) * (at - lo);
}

/** Round to the metric's own grain, so the sentence reads like the readouts. */
function grain(metric: Pick<Metric, "type" | "unit" | "options">, n: number): number {
  if (metric.type === "duration") return Math.round(n / 60); // minutes
  if (metric.type === "scale") return Math.round(n);
  const step = Number(metric.options?.step) > 0 ? Number(metric.options?.step) : /^h(ours?|rs?)?$/i.test(metric.unit ?? "") ? 0.5 : 1;
  return Math.round(n / step) * step;
}

/**
 * The descriptive sentence (SCREENS §8.2), from the middle of the data: the 25th to 75th
 * percentile for numbers, the most common answer for choices.
 */
export function summarise(metric: Pick<Metric, "type" | "unit" | "options">, values: DayValue[], range: Range): string {
  if (values.length === 0) return `Nothing logged in the last ${range} days.`;
  const nums = values.map((v) => v.num).filter((n): n is number => n !== null).sort((a, b) => a - b);
  const span = (lo: number, hi: number, show: (n: number) => string, unit = "") =>
    lo === hi ? `Most days are around ${show(lo)}${unit}.` : `Most days fall between ${show(lo)} and ${show(hi)}${unit}.`;
  switch (metric.type) {
    case "number":
    case "duration": {
      const lo = grain(metric, percentile(nums, 0.25));
      const hi = grain(metric, percentile(nums, 0.75));
      if (metric.type === "duration") return span(lo, hi, (n) => String(n), " minutes");
      return span(lo, hi, formatValue, metric.unit ? ` ${metric.unit}` : "");
    }
    case "scale": {
      const lo = grain(metric, percentile(nums, 0.25));
      const hi = grain(metric, percentile(nums, 0.75));
      return lo === hi ? `Mostly ${lo} out of 5.` : `Mostly ${lo} to ${hi} out of 5.`;
    }
    case "boolean": {
      const yes = nums.filter((n) => n === 1).length;
      return `Yes on ${yes} of ${values.length} logged ${values.length === 1 ? "day" : "days"}.`;
    }
    case "choice": {
      const tally = choiceCounts(values, []);
      const [first, second] = tally;
      if (!first) return "";
      if (second && second.count === first.count) return `${first.choice} and ${second.choice}, about equally.`;
      return `Most often ${first.choice}: ${first.count} of ${values.length} days.`;
    }
    default:
      return `${values.length} ${values.length === 1 ? "entry" : "entries"} in the last ${range} days.`;
  }
}

/** Counts per option, most first; the metric's own options are listed even at 0. */
export function choiceCounts(values: DayValue[], options: string[]): { choice: string; count: number }[] {
  const tally = new Map(options.map((o) => [o, 0]));
  for (const v of values) if (v.text) tally.set(v.text, (tally.get(v.text) ?? 0) + 1);
  return [...tally].map(([choice, count]) => ({ choice, count })).sort((a, b) => b.count - a.count);
}

// ---------------------------------------------------------------- the whole view

export function buildHistory(rows: HistoryRows, metricId: string, range: Range, today: DayKey = dayKey()): MetricHistory | null {
  const metric = rows.metrics.find((m) => m.id === metricId && live(m));
  const tracker = metric && rows.trackers.find((t) => t.id === metric.tracker_id && live(t));
  const area = tracker && rows.areas.find((a) => a.id === tracker.area_id && live(a));
  if (!metric || !tracker || !area) return null;

  const events = rows.events.filter(live);
  const all = valuesByDay(events, versionChain(metric, rows.metrics));
  const start = addDays(today, 1 - range);
  const days = [];
  for (let day = start; day <= today; day = addDays(day, 1)) {
    const v = all.get(day);
    days.push({ day, num: v?.num ?? null, text: v?.text ?? null, logged: !!v });
  }
  const inRange = days.filter((d) => d.logged);

  // "6 of the last 7 days logged · best run 12": counted, never reset (D-018).
  let lastWeek = 0;
  for (let n = 0; n < 7; n++) if (all.has(addDays(today, -n))) lastWeek++;
  const best = bestRun(new Set(all.keys()), tracker, today);
  const caption = [lastWeek > 0 ? `${lastWeek} of the last 7 days logged` : "", best > 1 ? `best run ${best}` : ""]
    .filter(Boolean)
    .join(" · ");

  const siblings = rows.metrics
    .filter((m) => live(m) && !m.archived_at && m.tracker_id === tracker.id && m.id !== metric.id)
    .sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0));
  const siblingValues = new Map(
    siblings.map((s) => {
      const values = valuesByDay(events, versionChain(s, rows.metrics));
      return [s.id, new Map([...values].map(([day, v]) => [day, displayValue(s, v)]))];
    }),
  );

  return {
    metric,
    tracker,
    area,
    siblings,
    days,
    logged: inRange.length,
    summary: summarise(metric, inRange, range),
    caption,
    level: area.gamified ? levelFor(areaXp(rows, area.id)) : null,
    siblingValues,
  };
}

/** XP for an area: +10 per log of its metrics, +20 per task of it completed (P1-17's rule). */
export function areaXp(rows: Pick<HistoryRows, "trackers" | "metrics" | "events" | "tasks">, areaId: string): number {
  const trackers = new Set(rows.trackers.filter((t) => live(t) && t.area_id === areaId).map((t) => t.id));
  const metrics = new Set(rows.metrics.filter((m) => live(m) && trackers.has(m.tracker_id)).map((m) => m.id));
  const tasks = new Set(rows.tasks.filter((t) => t.area_id === areaId).map((t) => t.id));
  let logs = 0;
  let done = 0;
  for (const e of rows.events) {
    if (counts(e) && e.metric_id && metrics.has(e.metric_id)) logs++;
    else if (e.kind === "task_done" && live(e) && e.task_id && tasks.has(e.task_id)) done++;
  }
  return xpFor(logs, done);
}
