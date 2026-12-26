/** The calendar grid's rows, live from the device's store (P3-14). Nothing calls the laptop. */

import { useLiveQuery } from "dexie-react-hooks";

import { type GridDay, type GridRows, type PlanPreview, buildDay } from "../../lib/calendarGrid";
import { calendarRows } from "../../lib/calendarDay";
import type { Colour } from "../../lib/colours";
import type { DayKey } from "../../lib/dates";
import { getDB, getMeta } from "../../lib/db";
import { loadPlan } from "../../lib/goals";
import { planItems, planSlots } from "../../lib/goalSlots";
import { GOAL_FREE_WINDOW_KEY, type FreeWindow } from "../../lib/goalStats";
import { CALENDAR_COLOURS_KEY } from "../../lib/settings";

async function loadRows(): Promise<GridRows> {
  const db = getDB();
  const [tasks, done, calendar, goals, calendarColours, window] = await Promise.all([
    db.tasks.toArray(),
    db.events.where("kind").equals("task_done").toArray(),
    calendarRows(db),
    db.nodes.where("type").equals("goal").filter((n) => !n.deleted_at).toArray(),
    getMeta<Record<string, Colour>>(db, CALENDAR_COLOURS_KEY),
    getMeta<FreeWindow | null>(db, GOAL_FREE_WINDOW_KEY),
  ]);
  return { tasks, done, calendar, goals, calendarColours: calendarColours ?? {}, window: window ?? null } as unknown as GridRows;
}

/** A plan that hasn't started, with the times Start would give it; null for any other. */
async function loadPreview(goalId: string | undefined, today: DayKey): Promise<PlanPreview | null> {
  if (!goalId) return null;
  const goal = await getDB().nodes.get(goalId);
  const meta = goal?.metadata as Record<string, unknown> | undefined;
  if (!goal || goal.deleted_at || goal.type !== "goal" || meta?.draft || meta?.starts_on) return null;
  const plan = await loadPlan(goalId);
  const { slots } = await planSlots(plan);
  const titles = Object.fromEntries(plan.targets.map((t) => [t.id, String(t.title)]));
  return { goal, items: planItems(plan, today), titles, slots };
}

export interface CalendarView {
  days: GridDay[];
  preview: PlanPreview | null;
}

export function useCalendar(days: readonly DayKey[], today: DayKey, planId: string | undefined): CalendarView | undefined {
  return useLiveQuery(async () => {
    const [rows, preview] = await Promise.all([loadRows(), loadPreview(planId, today)]);
    return { days: days.map((day) => buildDay(rows, day, preview, today)), preview };
  }, [days.join(), today, planId]);
}
