/**
 * Sundays on Today (P3-09, D-093): the companion's note links to Weekly adjust for each running
 * goal, "Your goals' week is ready to look at". A link, never a badge or a count. The day is the
 * device's own, as Today's is (PROGRESS_PHASE_3 follow-up 4).
 */

import { useLiveQuery } from "dexie-react-hooks";

import { type DayKey, isoWeekday } from "../../lib/dates";
import { type SyncRow, getDB } from "../../lib/db";
import { goalState } from "../goals/list";

export const isSunday = (day: DayKey) => isoWeekday(day) === 7;

/** The goals whose week is worth a look: running ones (a paused goal rests). */
export function weekGoals(goals: readonly SyncRow[]): { id: string; title: string }[] {
  return goals
    .filter((g) => g.deleted_at == null && g.type === "goal" && goalState(g) === "running")
    .sort((a, b) => a.created_at.localeCompare(b.created_at) || a.id.localeCompare(b.id))
    .map((g) => ({ id: g.id, title: String(g.title) }));
}

export function useGoalsWeek(day: DayKey): { id: string; title: string }[] {
  return (
    useLiveQuery(
      async () => (isSunday(day) ? weekGoals(await getDB().nodes.where("type").equals("goal").toArray()) : []),
      [day],
    ) ?? []
  );
}
