/**
 * Changing a task's day, time and length (P3-12, D-098g, D-098h): the rules behind TaskSheet.
 * Written on the device through the repository, so it works offline; the laptop sends a timed
 * task to Google later. Only what changed is written, and Undo puts exactly that back.
 */

import { getDB } from "../../lib/db";
import { update } from "../../lib/repo";
import type { Task } from "../../lib/types";
import type { Undo } from "./data";

/** The length a timed task gets in the calendar while it has none of its own (D-098g). */
export const DEFAULT_MINUTES = 30;

export interface TaskDraft {
  /** A one-off task's day; a repeating task keeps its days (D-110 brings those). */
  day: string;
  /** "HH:MM", or "" for no time. */
  time: string;
  minutes: number | null;
}

/** "18:00" → "18:00:00", as the laptop stores it; null for no time (or half a one). */
export function startTime(time: string): string | null {
  return /^([01]\d|2[0-3]):[0-5]\d$/.test(time) ? `${time}:00` : null;
}

export function draftOf(task: Task): TaskDraft {
  return { day: task.due_date ?? "", time: task.start_time?.slice(0, 5) ?? "", minutes: task.est_minutes };
}

type Changes = Partial<Pick<Task, "due_date" | "start_time" | "est_minutes">>;

/** The fields to write: empty when nothing changed, null while the draft can't be saved. */
export function changesOf(task: Task, draft: TaskDraft): Changes | null {
  const changes: Changes = {};
  if (!task.rrule) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(draft.day)) return null;
    if (draft.day !== task.due_date) changes.due_date = draft.day;
  }
  const time = startTime(draft.time);
  if (time !== startTime(draftOf(task).time)) changes.start_time = time;
  if (draft.minutes !== task.est_minutes) changes.est_minutes = draft.minutes;
  return changes;
}

export async function saveTask(task: Task, changes: Changes): Promise<Undo> {
  const before = await getDB().tasks.get(task.id);
  await update("tasks", task.id, changes);
  const back = Object.fromEntries(Object.keys(changes).map((key) => [key, before?.[key] ?? null]));
  return async () => void (await update("tasks", task.id, back));
}
