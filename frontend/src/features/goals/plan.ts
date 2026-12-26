/**
 * The plan screen's words and hand-written lines (P3-07, SCREENS §10.3), kept apart from the
 * screen so they can be tested.
 *
 * - **Fits your week:** the numbers come from P3-03's `goalFit` (SQL's twin on the device);
 *   this only says them. Over budget never turns red: the fill reaches the end and the caption
 *   offers [Trim it].
 * - **Lines by hand** ("Write a plan yourself"): a milestone takes one month of the goal's
 *   span; a weekly action its minutes and days; a first-week action its length.
 * - **Times in the week** (P3-13): how a slot reads, and what an edited line keeps of it.
 */

import { type DayKey, addDays, startOfDay } from "../../lib/dates";
import type { PlanSlots, Slot } from "../../lib/goalSlots";
import type { Fit, WeekStats } from "../../lib/goalStats";
import { roundHalfUp } from "../../lib/goalStats";
import { type Plan, type Row, currentTargets, minutesEach } from "../../lib/goals";
import { newId } from "../../lib/ids";
import { occursOn } from "../../lib/recurrence";
import { daysOf, duration, editedAction, isoDays, metaOf, monthOf, ruleFor } from "./guide";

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

type Meta = Record<string, unknown>;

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

// ---------------------------------------------------------------- times in the week (P3-13)

const shortDay = new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short" });

/** "Today", "Tue 29 Dec". */
export function dayWords(day: DayKey, today: DayKey): string {
  return day === today ? "Today" : shortDay.format(startOfDay(day)).replace(",", "");
}

export type ShownSlot = Slot & { minutes?: number };

/** "Mon, Wed, Fri · 19:00 · 45 min", or a one-off's "Tue 29 Dec · 18:00 · 30 min". */
export function slotCaption(target: Row, slot: ShownSlot, today: DayKey): string {
  const m = metaOf(target);
  const weekly = Number(m.est_minutes ?? 0);
  const rule = typeof m.rrule === "string" ? m.rrule : slot.rrule;
  const minutes = slot.minutes ?? (m.kind === "action" && rule ? minutesEach(weekly, rule) : weekly);
  const days = m.kind === "action" ? daysOf(slot.rrule ?? m.rrule) : slot.due_date ? dayWords(slot.due_date, today) : "";
  return [days, slot.start_time, minutes ? duration(minutes) : null].filter(Boolean).join(" · ");
}

/** The times the plan's tasks already have: a started plan's, and a linked task's own. */
export function taskSlots(plan: Plan): Record<string, ShownSlot> {
  const out: Record<string, ShownSlot> = {};
  for (const target of currentTargets(plan)) {
    const task = plan.tasks?.find((t) => t.id === metaOf(target).task_id);
    if (typeof task?.start_time !== "string") continue;
    out[target.id] = {
      start_time: task.start_time.slice(0, 5),
      ...(task.rrule ? { rrule: task.rrule as string } : {}),
      ...(task.due_date ? { due_date: task.due_date as DayKey } : {}),
      ...(task.est_minutes ? { minutes: task.est_minutes as number } : {}),
    };
  }
  return out;
}

/** The first day a plan's slots fall on, from `today`: where "See it in your week" opens. Null
 * when that's today itself. */
export function firstSlotDay(slots: PlanSlots["slots"], today: DayKey): DayKey | null {
  const all = Object.values(slots);
  for (let n = 0; n < 14; n++) {
    const day = addDays(today, n);
    const on = all.some((s) => (s.rrule ? occursOn({ rrule: s.rrule, starts_on: today }, day) : s.due_date === day));
    if (on) return n === 0 ? null : day;
  }
  return null;
}

/** What the plan says under its switch; "settings" also links to the free window. */
export function slotsNote(slots: Pick<PlanSlots, "on" | "hasWindow" | "untimed">): { text: string; settings: boolean } | null {
  if (!slots.on) return null;
  if (!slots.hasWindow) return { text: "Set when goals can have time, and Spark can give these a time.", settings: true };
  const n = slots.untimed.length;
  if (n === 0) return null;
  return { text: n === 1 ? "1 action has no time yet." : `${n} actions have no time yet.`, settings: false };
}

/** A line's slot as the sheet edits it. */
export interface SlotDraft {
  /** "HH:MM", or "" for none. */
  time: string;
  days: readonly number[];
  day: DayKey | null;
  /** Let Spark choose: forget what was set. */
  auto: boolean;
}

/**
 * An action's or one-off's metadata after its sheet. A time or day the person changed is theirs
 * and stays put; what they left alone is still Spark's to place. Days Spark moved are only
 * written down when the person sets a time on them.
 */
export function editedSlot(meta: Meta, shown: SlotDraft, next: SlotDraft, minutes: number): Meta {
  const timed = next.time !== shown.time;
  const daysChanged = [...next.days].sort().join() !== [...shown.days].sort().join();
  let out: Meta;
  if (meta.kind === "action") {
    out = editedAction(meta, minutes, daysChanged || (timed && next.time) ? next.days : isoDays(meta.rrule));
  } else {
    out = { ...meta, est_minutes: minutes };
    if (next.auto) out.due_date = null;
    else if (next.day && (next.day !== shown.day || (timed && next.time))) out.due_date = next.day;
  }
  if (next.auto) return { ...out, start_time: null, no_time: null };
  if (timed) return next.time ? { ...out, start_time: next.time, no_time: null } : { ...out, start_time: null, no_time: true };
  return out;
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
