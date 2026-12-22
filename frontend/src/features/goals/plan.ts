/**
 * The plan screen's words and hand-written lines (P3-07, SCREENS §10.3), kept apart from the
 * screen so they can be tested.
 *
 * - **Fits your week:** the numbers come from P3-03's `goalFit` (SQL's twin on the device);
 *   this only says them. Over budget never turns red: the fill reaches the end and the caption
 *   offers [Trim it].
 * - **Lines by hand** ("Write a plan yourself"): a milestone takes one month of the goal's
 *   span; a weekly action its minutes and days; a first-week action its length.
 */

import { type DayKey, addDays } from "../../lib/dates";
import type { Fit, WeekStats } from "../../lib/goalStats";
import { roundHalfUp } from "../../lib/goalStats";
import type { Row } from "../../lib/goals";
import { newId } from "../../lib/ids";
import { monthOf, ruleFor } from "./guide";

// ---------------------------------------------------------------- Fits your week

/** Hours as the panel writes them: 270 → "4.5", 360 → "6", 20 → "0.3". */
export function hours(minutes: number): string {
  return String(roundHalfUp((minutes / 60) * 10) / 10);
}

/** "about 2 hours", "about an hour", "about 40 minutes": an amount said loosely. */
export function about(minutes: number): string {
  if (minutes < 45) return `about ${Math.max(5, roundHalfUp(minutes / 5) * 5)} minutes`;
  const halves = roundHalfUp(minutes / 30) / 2;
  return halves === 1 ? "about an hour" : `about ${halves} hours`;
}

/** "an hour", "1.5 hours", "40 minutes": slack said exactly enough. */
function amount(minutes: number): string {
  if (minutes < 60) return `${minutes} minutes`;
  if (minutes === 60) return "an hour";
  return `${hours(minutes)} hours`;
}

export interface FitWords {
  figures: string;
  /** 0–1: how much of the outline the ink fills. */
  fill: number;
  over: boolean;
  caption: string;
  /** Only when every running goal together passes the week total (D-094). */
  allGoals: string | null;
}

export function fitWords(fit: Fit): FitWords {
  const planned = fit.planned_minutes;
  const available = fit.goal_minutes;
  const over = fit.over_minutes > 0;
  const slack = available - planned;
  const caption = over
    ? `${capital(about(fit.over_minutes))} more than you have. Want me to trim it?`
    : slack === 0
      ? "Uses all the hours you gave."
      : `Leaves ${amount(slack)} of slack, based on the hours you gave.`;
  const allOver = fit.all_goals_over_minutes ?? 0;
  return {
    figures: `${hours(planned)} of ${hours(available)} hours`,
    fill: available > 0 ? Math.min(1, planned / available) : planned > 0 ? 1 : 0,
    over,
    caption,
    allGoals:
      allOver > 0 && fit.week_minutes !== null
        ? `With your other goals, that’s ${about(allOver)} more than the ${hours(fit.week_minutes)} you have for goals each week.`
        : null,
  };
}

const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

// ---------------------------------------------------------------- this week (the goal page, P3-08)

export interface WeekWords {
  /** SCREENS §10.4's "{planned} h planned · about {done} h done". */
  figures: string;
  /** 0–1: how much of the planned hours is done. */
  fill: number;
  /** "3 of 5 this week", or why nothing's counted. */
  caption: string;
}

export function weekWords(stats: WeekStats, paused: boolean): WeekWords {
  const planned = stats.planned_minutes;
  const done = stats.done_minutes;
  let caption: string;
  if (stats.days === 0) caption = paused ? "Paused, so nothing’s counted this week." : "Nothing to count this week yet.";
  else if (stats.things === 0) caption = "Nothing planned for this week.";
  else caption = `${stats.things_done} of ${stats.things} this week${paused ? ", until it was paused" : ""}`;
  return {
    figures: `${hours(planned)} h planned · about ${hours(done)} h done`,
    fill: planned > 0 ? Math.min(1, done / planned) : 0,
    caption,
  };
}

// ---------------------------------------------------------------- the goal's months

export interface Month {
  key: string;
  label: string;
  start: DayKey;
  end: DayKey;
}

const lastOfMonth = (key: string): DayKey => {
  const [y, m] = key.split("-").map(Number) as [number, number];
  const day = new Date(Date.UTC(y, m, 0)).getUTCDate();
  return `${key}-${String(day).padStart(2, "0")}`;
};

const nextMonth = (key: string): string => {
  const [y, m] = key.split("-").map(Number) as [number, number];
  return m === 12 ? `${y + 1}-01` : `${y}-${String(m + 1).padStart(2, "0")}`;
};

/** The months a goal of `weeks` weeks from `from` touches, each clipped to that span. */
export function monthsOf(from: DayKey, weeks: number): Month[] {
  const last = addDays(from, Math.max(1, weeks) * 7 - 1);
  const months: Month[] = [];
  for (let key = from.slice(0, 7); key <= last.slice(0, 7); key = nextMonth(key)) {
    const first = `${key}-01`;
    months.push({
      key,
      label: monthOf(first),
      start: first < from ? from : first,
      end: lastOfMonth(key) > last ? last : lastOfMonth(key),
    });
  }
  return months;
}

// ---------------------------------------------------------------- lines by hand

export type LineKind = "milestone" | "action" | "once";

export interface LineInput {
  title: string;
  /** milestone */
  month?: Month;
  /** action: minutes each time, ISO weekdays */
  each?: number;
  days?: readonly number[];
  /** once */
  minutes?: number;
}

/** A new line's node row (its goal and plan version are added by `addLine`). */
export function newLine(kind: LineKind, input: LineInput): { type: "milestone" | "target"; row: Row } {
  const title = input.title.trim();
  if (kind === "milestone") {
    const month = input.month!;
    return { type: "milestone", row: { id: newId(), title, metadata: { period_start: month.start, period_end: month.end } } };
  }
  if (kind === "action") {
    const days = [...new Set(input.days ?? [])];
    return {
      type: "target",
      row: {
        id: newId(),
        title,
        metadata: { kind: "action", rrule: ruleFor(days), est_minutes: Math.round(input.each ?? 0) * days.length },
      },
    };
  }
  return { type: "target", row: { id: newId(), title, metadata: { kind: "once", est_minutes: Math.round(input.minutes ?? 0) } } };
}
