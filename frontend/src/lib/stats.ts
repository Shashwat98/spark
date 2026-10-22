/**
 * Consistency and levels, computed on the device (SCREENS §2.4, §8.2; D-018). Shared by
 * Today's caption and metric history (P1-17), so both always say the same thing.
 *
 * Counts only ever go up: "3 days this week · best run 12". There's no current streak,
 * so nothing ever resets, and nothing is shown when there's nothing to count.
 */

import { type DayKey, addDays, daysBetween, isoWeekday, startOfWeek } from "./dates";

export interface CadenceLike {
  cadence: string;
  cadence_days: number[] | null;
}

/** Whether a tracker is due on a day (D-026). "Whenever" trackers are never due. */
export function dueOn(tracker: CadenceLike, day: DayKey): boolean {
  switch (tracker.cadence) {
    case "daily":
      return true;
    case "weekly":
    case "days":
      return (tracker.cadence_days ?? []).includes(isoWeekday(day));
    default:
      return false;
  }
}

/** Logged days from Monday of this week up to `today`. */
export function daysThisWeek(logged: ReadonlySet<DayKey>, today: DayKey): number {
  let count = 0;
  for (let day = startOfWeek(today); day <= today; day = addDays(day, 1)) {
    if (logged.has(day)) count++;
  }
  return count;
}

/**
 * The longest run of logged occurrences, by cadence:
 * - daily and whenever: consecutive days;
 * - weekly: consecutive weeks with a log on any day;
 * - chosen days: consecutive due days logged (logs on other days don't count).
 */
export function bestRun(logged: ReadonlySet<DayKey>, tracker: CadenceLike, today: DayKey): number {
  if (logged.size === 0) return 0;
  const days = [...logged].sort();
  if (tracker.cadence === "weekly") {
    const weeks = [...new Set(days.map(startOfWeek))];
    return longestRun(weeks, (a, b) => daysBetween(a, b) === 7);
  }
  if (tracker.cadence === "days") {
    let best = 0;
    let run = 0;
    for (let day = days[0]!; day <= today; day = addDays(day, 1)) {
      if (!dueOn(tracker, day)) continue;
      run = logged.has(day) ? run + 1 : 0;
      best = Math.max(best, run);
    }
    return best;
  }
  return longestRun(days, (a, b) => daysBetween(a, b) === 1);
}

function longestRun(sorted: DayKey[], follows: (a: DayKey, b: DayKey) => boolean): number {
  let best = sorted.length ? 1 : 0;
  let run = 1;
  for (let i = 1; i < sorted.length; i++) {
    run = follows(sorted[i - 1]!, sorted[i]!) ? run + 1 : 1;
    best = Math.max(best, run);
  }
  return best;
}

/** "3 days this week · best run 12", or "" when there's nothing to count yet. */
export function consistencyCaption(logged: ReadonlySet<DayKey>, tracker: CadenceLike, today: DayKey): string {
  const parts: string[] = [];
  const week = daysThisWeek(logged, today);
  if (week > 0) parts.push(`${week} ${week === 1 ? "day" : "days"} this week`);
  const best = bestRun(logged, tracker, today);
  if (best > 1) parts.push(`best run ${best}`);
  return parts.join(" · ");
}

// ---------------------------------------------------------------- XP and levels (PHASE_1_PLAN P1-17)

export const XP_PER_LOG = 10;
export const XP_PER_TASK = 20;

export function xpFor(logs: number, tasksDone: number): number {
  return logs * XP_PER_LOG + tasksDone * XP_PER_TASK;
}

/** level = floor(sqrt(XP / 100)): 100 XP is level 1, 400 level 2, 900 level 3. */
export function levelFor(xp: number): number {
  return Math.floor(Math.sqrt(Math.max(0, xp) / 100));
}

/** "Level 4" for the caption, or "" when levels are off for the area or it's still 0. */
export function levelLabel(gamified: boolean, xp: number): string {
  const level = levelFor(xp);
  return gamified && level > 0 ? `Level ${level}` : "";
}
