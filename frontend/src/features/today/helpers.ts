/**
 * Small pure helpers for Today's components (kept apart so component files only export
 * components, for fast refresh).
 */

import { type DayKey, daysBetween, startOfDay } from "../../lib/dates";
import type { Metric } from "../../lib/types";
import type { DayEvent } from "../../lib/calendarDay";
import type { PathItem, TodayView } from "./data";

// ---------------------------------------------------------------- the day dial

const C = 80;
export const DIAL_RADIUS = 70;

/** A point on the dial for a time of day in hours (0–24): midnight at the bottom, noon at the top, clockwise. */
export function dialPoint(hours: number, radius = DIAL_RADIUS): { x: number; y: number } {
  const angle = ((hours - 12) / 24) * 2 * Math.PI;
  return { x: C + radius * Math.sin(angle), y: C - radius * Math.cos(angle) };
}

// ---------------------------------------------------------------- the path

/** §2.3: at most five rows, then "+3 more". */
export const MAX_VISIBLE = 5;

export type PathEntry = { kind: "task"; item: PathItem; open: boolean } | { kind: "event"; event: DayEvent };

/** Anything to show on the path: tasks, a repeating task coming up, or calendar events. */
export function hasPath(view: TodayView): boolean {
  const { path, stillOpen, upcoming, calendar } = view;
  return path.length > 0 || stillOpen.length > 0 || !!upcoming || calendar.timed.length > 0 || calendar.allDay.length > 0;
}

/** A row's time, "18:00": the occurrence's own when it was moved (P3-14). */
const timeOf = (item: PathItem) => (item.at ? item.at.time : (item.task.start_time?.slice(0, 5) ?? null));

/** A timed task's start on the day, in milliseconds; null for an untimed one. */
function taskStart(item: PathItem, day: DayKey): number | null {
  const time = timeOf(item);
  if (!time) return null;
  const [h, m] = time.split(":").map(Number);
  const at = startOfDay(day);
  at.setHours(h ?? 0, m ?? 0);
  return at.getTime();
}

/** The line under a task: its time when it has one (P3-11), then its area. "18:00 · Music". */
export function taskCaption(item: PathItem): string {
  return [timeOf(item), item.task.area_id ? item.areaName : null].filter(Boolean).join(" · ");
}

/** The path's rows (P3-11): the day's untimed tasks as before, then timed tasks and calendar
 * events together in time order (a task first when they start together), then "Still open". */
export function pathEntries(view: TodayView): PathEntry[] {
  const untimed: PathEntry[] = [];
  const timed: { at: number; order: number; entry: PathEntry }[] = [];
  for (const item of view.path) {
    const at = taskStart(item, view.day);
    if (at === null) untimed.push({ kind: "task", item, open: false });
    else timed.push({ at, order: 0, entry: { kind: "task", item, open: false } });
  }
  for (const event of view.calendar.timed) timed.push({ at: event.from, order: 1, entry: { kind: "event", event } });
  timed.sort((a, b) => a.at - b.at || a.order - b.order);
  return [
    ...untimed,
    ...timed.map((t) => t.entry),
    ...view.stillOpen.map((item): PathEntry => ({ kind: "task", item, open: true })),
  ];
}

const weekday = new Intl.DateTimeFormat("en-GB", { weekday: "long" });

/** "Tomorrow · Practice scales 20 min", "Thursday · Run". */
export function upcomingLabel(upcoming: NonNullable<TodayView["upcoming"]>, today: DayKey): string {
  const when = daysBetween(today, upcoming.day) === 1 ? "Tomorrow" : weekday.format(startOfDay(upcoming.day));
  const minutes = upcoming.task.est_minutes ? ` ${upcoming.task.est_minutes} min` : "";
  return `${when} · ${upcoming.task.title}${minutes}`;
}

// ---------------------------------------------------------------- logging controls

/** Default quick amounts for a duration (SCREENS §2.4): 15 / 30 / 45 / Other. */
export const DEFAULT_QUICK_MINUTES = [15, 30, 45];

/** A number's step: the metric's own, else ½ for hours and 1 otherwise (SCREENS §2.4). */
export function stepFor(metric: Pick<Metric, "unit" | "options">): number {
  const own = Number(metric.options?.step);
  if (own > 0) return own;
  return /^(h|hr|hrs|hour|hours)$/i.test(metric.unit?.trim() ?? "") ? 0.5 : 1;
}
