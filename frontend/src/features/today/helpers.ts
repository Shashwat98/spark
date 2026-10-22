/**
 * Small pure helpers for Today's components (kept apart so component files only export
 * components, for fast refresh).
 */

import { type DayKey, daysBetween, startOfDay } from "../../lib/dates";
import type { Metric } from "../../lib/types";
import type { TodayView } from "./data";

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
