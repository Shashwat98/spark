/**
 * Repeat rules on the device, mirroring backend/app/services/tasks.py (D-029, D-042,
 * D-044): RFC 5545 rules without DTSTART, day-level only, with the task's `starts_on` as
 * DTSTART. Today is built from local data, so the phone expands rules itself, offline.
 * If the two ever disagree, the laptop refuses the completion and it "needs a look".
 *
 * One occurrence can be moved, resized or skipped (P3-14, D-114; tasks.py explains): the
 * task's `exceptions` say so by its original day, which stays its name in `occurrence_date`.
 * `occursOn` answers for the rule alone; `occurrencesOn` says what's really on a day.
 */

import { RRule } from "rrule";

import type { components } from "./api-types";
import { type DayKey, addDays } from "./dates";

const FREQUENCIES = new Set(["DAILY", "WEEKLY", "MONTHLY", "YEARLY"]);
const TIME_PARTS = ["BYHOUR", "BYMINUTE", "BYSECOND"];

/** Upper-case, drop an optional "RRULE:" prefix, and check it's a day-level rule. */
export function normaliseRrule(text: string): string {
  const rule = text.trim().toUpperCase().replace(/^RRULE:/, "");
  if (rule.includes("\n") || rule.includes("DTSTART")) {
    throw new Error("Send the repeat rule without DTSTART; the start date goes in starts_on.");
  }
  const parts = new Map<string, string>();
  for (const part of rule.split(";")) {
    const [key, value] = part.split("=", 2);
    if (!key || !value) throw new Error(`“${text}” isn't a valid repeat rule.`);
    parts.set(key, value);
  }
  if (!FREQUENCIES.has(parts.get("FREQ") ?? "")) throw new Error("Tasks repeat daily, weekly, monthly or yearly.");
  if (TIME_PARTS.some((part) => parts.has(part))) throw new Error("Tasks repeat on days, not at times of day.");
  return rule;
}

// rrule works in "floating" UTC dates: a day is its UTC midnight, whatever the time zone.
const floating = (day: DayKey) => new Date(`${day}T00:00:00Z`);

const cache = new Map<string, RRule>();

export function parseRrule(text: string, startsOn: DayKey): RRule {
  const key = `${startsOn}|${text}`;
  let rule = cache.get(key);
  if (!rule) {
    rule = new RRule({ ...RRule.parseString(normaliseRrule(text)), dtstart: floating(startsOn) });
    cache.set(key, rule);
  }
  return rule;
}

export interface Repeating {
  rrule: string | null;
  starts_on: string | null;
}

/** Whether a repeating task has an occurrence on `day` (tasks.py `occurs_on`). */
export function occursOn(task: Repeating, day: DayKey): boolean {
  if (!task.rrule || !task.starts_on || day < task.starts_on) return false;
  try {
    const midnight = floating(day);
    return parseRrule(task.rrule, task.starts_on).between(midnight, midnight, true).length > 0;
  } catch {
    return false; // A rule the laptop would refuse never shows up on Today.
  }
}

export type DayChange = components["schemas"]["DayChange"];

/** What a task row says about when it is; times as stored ("18:00:00"). */
export interface Scheduled extends Repeating {
  start_time?: string | null;
  est_minutes?: number | null;
  exceptions?: Record<string, DayChange> | null;
}

export interface Occurrence {
  /** The rule's day: the occurrence's name. */
  original: DayKey;
  day: DayKey;
  /** "HH:MM", or null for no time. */
  time: string | null;
  minutes: number | null;
  skipped: boolean;
}

/** The occurrence the rule puts on `original`, as it was changed (tasks.py `occurrence_of`). */
export function occurrenceOf(task: Scheduled, original: DayKey): Occurrence | null {
  if (!occursOn(task, original)) return null;
  const usual = { original, day: original, time: task.start_time?.slice(0, 5) ?? null, minutes: task.est_minutes ?? null };
  const change = task.exceptions?.[original];
  if (!change || change.skip) return { ...usual, skipped: Boolean(change) };
  return {
    original,
    day: change.day!,
    time: change.start_time ?? null,
    minutes: change.est_minutes ?? usual.minutes,
    skipped: false,
  };
}

/** A repeating task's occurrences on `day` (tasks.py `occurrences_on`): the rule's own unless
 * it was moved away or skipped, then any moved here, by original day. */
export function occurrencesOn(task: Scheduled, day: DayKey): Occurrence[] {
  const own = occurrenceOf(task, day);
  const found = own && own.day === day && !own.skipped ? [own] : [];
  for (const key of Object.keys(task.exceptions ?? {}).sort()) {
    if (key === day || task.exceptions![key]!.day !== day) continue;
    const moved = occurrenceOf(task, key);
    if (moved) found.push(moved);
  }
  return found;
}

const DAY_NAMES: Record<string, string> = { MO: "Mon", TU: "Tue", WE: "Wed", TH: "Thu", FR: "Fri", SA: "Sat", SU: "Sun" };
const UNITS: Record<string, string> = { DAILY: "day", WEEKLY: "week", MONTHLY: "month", YEARLY: "year" };

/** A rule in words: "Repeats every day", "Repeats on Mon, Wed", "Repeats every 2 weeks on Mon".
 * Rules can come from Google too (P3-12), so monthly and yearly ones are said plainly. */
export function repeatLabel(text: string): string {
  const parts = new Map(text.toUpperCase().replace(/^RRULE:/, "").split(";").map((p) => p.split("=", 2) as [string, string]));
  const freq = parts.get("FREQ") ?? "";
  const every = Number(parts.get("INTERVAL") ?? 1);
  const unit = UNITS[freq] ?? "week";
  const codes = parts.get("BYDAY")?.split(",") ?? [];
  const days = freq === "WEEKLY" ? Object.keys(DAY_NAMES).filter((d) => codes.includes(d)).map((d) => DAY_NAMES[d]) : [];
  const on = days.length ? ` on ${days.join(", ")}` : "";
  if (every > 1) return `Repeats every ${every} ${unit}s${on}`;
  return on ? `Repeats${on}` : `Repeats every ${unit}`;
}

/** The first occurrence after `day`, looking at most `within` days ahead. */
export function nextOccurrence(task: Scheduled, day: DayKey, within = 7): DayKey | null {
  for (let n = 1; n <= within; n++) {
    const next = addDays(day, n);
    if (occurrencesOn(task, next).length) return next;
  }
  return null;
}
