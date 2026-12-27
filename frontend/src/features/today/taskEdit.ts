/**
 * Changing a task's day, time and length (P3-12, D-098g, D-098h; P3-14, D-114): the rules
 * behind TaskSheet and moving a block on the calendar. Written on the device through the
 * repository, so it works offline; the laptop sends a timed task to Google later. Only what
 * changed is written, and Undo puts exactly that back.
 *
 * A repeating task's change is for one occurrence ("This one": an entry in `exceptions`) or
 * for all of them ("Every week": the task takes the time and length, and in a weekly rule
 * that weekday becomes the new one). All of them on another day only works for a weekly rule
 * that doesn't have that weekday already; `canEvery` says so.
 */

import { type DayKey, isoWeekday, startOfWeek } from "../../lib/dates";
import { getDB } from "../../lib/db";
import { type DayChange, type Occurrence, normaliseRrule, occursOn } from "../../lib/recurrence";
import { update } from "../../lib/repo";
import type { Task } from "../../lib/types";
import type { Undo } from "./data";

/** The length a timed task gets in the calendar while it has none of its own (D-098g). */
export const DEFAULT_MINUTES = 30;

export interface TaskDraft {
  /** The day it's on; a repeating task without an occurrence keeps its days. */
  day: string;
  /** "HH:MM", or "" for no time. */
  time: string;
  minutes: number | null;
}

export type Scope = "one" | "every";

/** "18:00" → "18:00:00", as the laptop stores it; null for no time (or half a one). */
export function startTime(time: string): string | null {
  return /^([01]\d|2[0-3]):[0-5]\d$/.test(time) ? `${time}:00` : null;
}

export function draftOf(task: Task, occurrence: Occurrence | null = null): TaskDraft {
  if (occurrence) return { day: occurrence.day, time: occurrence.time ?? "", minutes: occurrence.minutes };
  return { day: task.due_date ?? "", time: task.start_time?.slice(0, 5) ?? "", minutes: task.est_minutes };
}

export type Changes = Partial<Pick<Task, "due_date" | "starts_on" | "rrule" | "start_time" | "est_minutes" | "exceptions">>;

const isDay = (text: string) => /^\d{4}-\d{2}-\d{2}$/.test(text);

/** The fields to write: empty when nothing changed, null while the draft can't be saved. */
export function changesOf(
  task: Task,
  draft: TaskDraft,
  occurrence: Occurrence | null = null,
  scope: Scope = "one",
): Changes | null {
  if (task.rrule && occurrence) {
    if (!isDay(draft.day)) return null;
    if (scope === "one") return oneDay(task, occurrence, draft);
    return everyDay(task, occurrence, draft);
  }
  const changes: Changes = {};
  if (!task.rrule) {
    if (!isDay(draft.day)) return null;
    if (draft.day !== task.due_date) changes.due_date = draft.day;
  }
  return Object.assign(changes, timeChanges(task, draft));
}

function timeChanges(task: Task, draft: TaskDraft): Changes {
  const changes: Changes = {};
  const time = startTime(draft.time);
  if (time !== startTime(draftOf(task).time)) changes.start_time = time;
  if (draft.minutes !== task.est_minutes) changes.est_minutes = draft.minutes;
  return changes;
}

// ---------------------------------------------------------------- this one

const orNull = (map: Record<string, DayChange>) => (Object.keys(map).length ? map : null);

function without(task: Task, original: DayKey): Record<string, DayChange> {
  const rest = { ...(task.exceptions ?? {}) };
  delete rest[original];
  return rest;
}

function oneDay(task: Task, was: Occurrence, draft: TaskDraft): Changes {
  const now = draftOf(task, was);
  const time = startTime(draft.time)?.slice(0, 5) ?? null;
  if (draft.day === now.day && time === was.time && draft.minutes === was.minutes) return {};
  const minutes = draft.minutes === task.est_minutes ? null : draft.minutes;
  const usual = draft.day === was.original && time === (task.start_time?.slice(0, 5) ?? null) && minutes === null;
  const exceptions = without(task, was.original);
  if (!usual) exceptions[was.original] = { skip: false, day: draft.day, start_time: time, est_minutes: minutes };
  return { exceptions: orNull(exceptions) };
}

/** Skip one occurrence: that day only, the rest stay. */
export function skipChanges(task: Task, original: DayKey): Changes {
  return {
    exceptions: { ...without(task, original), [original]: { skip: true, day: null, start_time: null, est_minutes: null } },
  };
}

/** Put one occurrence back as the others are, or null when it already is. */
export function usualChanges(task: Task, original: DayKey): Changes | null {
  return task.exceptions?.[original] ? { exceptions: orNull(without(task, original)) } : null;
}

// ---------------------------------------------------------------- every week

const CODES = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];
const codeOf = (day: DayKey) => CODES[isoWeekday(day) - 1]!;

/** The rule with the weekday of `from` moved to the weekday of `to`, or null when it can't be. */
function movedRule(task: Task, from: DayKey, to: DayKey): Pick<Changes, "rrule" | "starts_on"> | null {
  if (codeOf(from) === codeOf(to)) return {};
  const parts = new Map(normaliseRrule(task.rrule!).split(";").map((p) => p.split("=", 2) as [string, string]));
  if (parts.get("FREQ") !== "WEEKLY") return null;
  // Every n weeks, another week's day would be another set of weeks.
  if (Number(parts.get("INTERVAL") ?? 1) > 1 && startOfWeek(from) !== startOfWeek(to)) return null;
  const days = parts.get("BYDAY")?.split(",") ?? [codeOf(task.starts_on!)];
  if (!days.includes(codeOf(from)) || days.includes(codeOf(to))) return null;
  const moved = days.map((d) => (d === codeOf(from) ? codeOf(to) : d)).sort((a, b) => CODES.indexOf(a) - CODES.indexOf(b));
  parts.set("BYDAY", moved.join(","));
  const rrule = [...parts].map(([k, v]) => `${k}=${v}`).join(";");
  // Its first day moved earlier: start there, so that week isn't left out.
  return { rrule, ...(from === task.starts_on && to < from ? { starts_on: to } : {}) };
}

/** Whether "Every week" can take this draft's day. */
export function canEvery(task: Task, was: Occurrence, draft: Pick<TaskDraft, "day">): boolean {
  return isDay(draft.day) && movedRule(task, was.original, draft.day) !== null;
}

function everyDay(task: Task, was: Occurrence, draft: TaskDraft): Changes | null {
  const rule = movedRule(task, was.original, draft.day);
  if (rule === null) return null;
  const changes: Changes = { ...rule, ...timeChanges(task, draft) };
  // This one is now like the others, and a change to a day the rule no longer has goes.
  const next = { ...task, ...changes };
  const kept = Object.fromEntries(Object.entries(without(task, was.original)).filter(([day]) => occursOn(next, day)));
  if (Object.keys(kept).length !== Object.keys(task.exceptions ?? {}).length) changes.exceptions = orNull(kept);
  return changes;
}

/** "Every week", "Every day", "Every month": what changing them all is called. */
export function everyLabel(rule: string): string {
  const unit = { DAILY: "day", MONTHLY: "month", YEARLY: "year" }[/FREQ=(\w+)/.exec(rule)?.[1] ?? ""];
  return `Every ${unit ?? "week"}`;
}

// ---------------------------------------------------------------- writing

export async function saveTask(task: Task, changes: Changes): Promise<Undo> {
  const before = await getDB().tasks.get(task.id);
  await update("tasks", task.id, changes);
  const back = Object.fromEntries(Object.keys(changes).map((key) => [key, before?.[key] ?? null]));
  return async () => void (await update("tasks", task.id, back));
}
