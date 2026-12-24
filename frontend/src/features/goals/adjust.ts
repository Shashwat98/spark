/**
 * Weekly adjust's logic (P3-09, SCREENS §10.4, D-107), kept apart from the screen so it can be
 * tested.
 *
 * - **The week** is this one, Monday to Sunday (the owner's choice): on Sunday the whole week,
 *   earlier the week so far. "Next week" starts the coming Monday.
 * - **Planned and done** comes from the device's own numbers (`weekStats(...).items`): done,
 *   partly done ("2 of 3") or not started. Only a one-off not started can be carried over
 *   (the owner's choice); a recurring action keeps repeating anyway.
 * - **Hours free next week** default to the goal's own hours, capped by what the hours a week
 *   for all goals leave after the other running goals (P3-03's numbers; the calendar joins in
 *   P3-11). Fewer than the plan's hours a week → the lighter-week card.
 * - **The next version** (`nextTargets`) lists every current target the plan keeps, with the
 *   person's choices: carried one-offs move to next Monday, kept proposals become one-offs for
 *   next week, a lighter week or "Back to the full plan" edits the weekly targets. A done
 *   one-off from an earlier week leaves the plan (its task stays done). Nothing is written
 *   unless the person chose something.
 */

import { type DayKey, addDays } from "../../lib/dates";
import type { LighterTarget } from "../../lib/goalAdjust";
import type { Plan, Row } from "../../lib/goals";
import { currentTargets } from "../../lib/goals";
import type { Fit, WeekItem } from "../../lib/goalStats";
import { newId } from "../../lib/ids";
import { metaOf } from "./guide";

type Meta = Record<string, unknown>;

export const nextMonday = (weekStart: DayKey): DayKey => addDays(weekStart, 7);

// ---------------------------------------------------------------- planned and done

export type ItemState = "done" | "partly" | "not_started";

export function itemState(item: Pick<WeekItem, "things" | "things_done">): ItemState {
  if (item.things_done >= item.things) return "done";
  return item.things_done > 0 ? "partly" : "not_started";
}

/** The right-hand words: "2 of 3" when partly done, else nothing. */
export const progressOf = (item: Pick<WeekItem, "things" | "things_done">): string | null =>
  itemState(item) === "partly" ? `${item.things_done} of ${item.things}` : null;

export const canCarry = (item: Pick<WeekItem, "kind" | "things" | "things_done">): boolean =>
  item.kind === "once" && itemState(item) === "not_started";

// ---------------------------------------------------------------- hours free next week

/** The hours free next week for this goal, in minutes, before the person changes them. */
export function freeDefault(goalMinutes: number, fit: Pick<Fit, "planned_minutes" | "all_goals_minutes" | "week_minutes">): number {
  if (fit.week_minutes === null) return goalMinutes;
  const others = fit.all_goals_minutes - fit.planned_minutes;
  return Math.max(0, Math.min(goalMinutes, fit.week_minutes - others));
}

/** The lighter-week card shows only when the hours free are fewer than the plan's (SCREENS §10.4). */
export const needsLighter = (freeMinutes: number, plannedMinutes: number) => freeMinutes < plannedMinutes;

/** The weekly targets a lighter week changed, and their full plan's minutes a week. */
export function fullPlan(plan: Plan): { targets: Row[]; minutes: number } | null {
  const lightened = currentTargets(plan).filter((t) => metaOf(t).full != null);
  if (!lightened.length) return null;
  let minutes = 0;
  for (const t of currentTargets(plan)) {
    const m = metaOf(t);
    if (m.kind === "once") continue;
    if (m.kind === "metric" && ((m.target as Meta | undefined)?.direction ?? "at_least") !== "at_least") continue;
    minutes += Number(((m.full as Meta | undefined) ?? m).est_minutes ?? 0);
  }
  return { targets: lightened, minutes };
}

// ---------------------------------------------------------------- the next version

export interface NextOnceChoice {
  title: string;
  minutes: number;
  task_id?: string | null;
}

export interface Choices {
  weekStart: DayKey;
  /** One-off targets carried over to next week. */
  carry: ReadonlySet<string>;
  /** Next week's one-offs kept (proposed, changed, or added by hand). */
  next: readonly NextOnceChoice[];
  /** Use the lighter week: the job's changed targets. */
  lighter?: readonly LighterTarget[] | null;
  /** Back to the full plan: put every lightened target back. */
  backToFull?: boolean;
}

export const chose = (c: Choices) => c.carry.size > 0 || c.next.length > 0 || !!c.lighter?.length || !!c.backToFull;

function dueOf(plan: Plan, target: Row): string | null {
  const m = metaOf(target);
  const task = m.task_id ? plan.tasks?.find((t) => t.id === m.task_id) : undefined;
  return ((task?.due_date as string | null | undefined) || (m.due_date as string | null | undefined) || (metaOf(plan.goal).starts_on as string | null | undefined)) ?? null;
}

function isDone(plan: Plan, target: Row): boolean {
  const m = metaOf(target);
  const task = m.task_id ? plan.tasks?.find((t) => t.id === m.task_id) : undefined;
  return task?.status === "done";
}

/** The targets of the plan's next version, as `adjustGoal` takes them; null when nothing was chosen. */
export function nextTargets(plan: Plan, choices: Choices): Row[] | null {
  if (!chose(choices)) return null;
  const monday = nextMonday(choices.weekStart);
  const lighter = new Map((choices.lighter ?? []).map((t) => [t.id, t]));
  const out: Row[] = [];
  for (const target of currentTargets(plan)) {
    const m = metaOf(target);
    if (m.kind === "once") {
      if (choices.carry.has(target.id)) {
        out.push({ id: target.id, metadata: { due_date: monday } });
        continue;
      }
      const due = dueOf(plan, target);
      if (isDone(plan, target) && due !== null && due < choices.weekStart) continue; // finished earlier
      out.push({ id: target.id });
      continue;
    }
    const light = lighter.get(target.id);
    if (light) {
      const edits: Meta = { est_minutes: light.metadata.est_minutes, full: light.metadata.full };
      if (light.metadata.rrule) edits.rrule = light.metadata.rrule;
      if (light.metadata.target) edits.target = light.metadata.target;
      out.push({ id: target.id, metadata: edits });
    } else if (choices.backToFull && m.full != null) {
      const full = m.full as Meta;
      const edits: Meta = { est_minutes: full.est_minutes, full: null };
      if (full.rrule) edits.rrule = full.rrule;
      if (full.target) edits.target = full.target;
      out.push({ id: target.id, metadata: edits });
    } else {
      out.push({ id: target.id });
    }
  }
  for (const once of choices.next) {
    const metadata: Meta = { kind: "once", due_date: monday, est_minutes: Math.max(0, Math.round(once.minutes)) };
    if (once.task_id) metadata.task_id = once.task_id;
    out.push({ id: newId(), title: once.title.trim(), metadata });
  }
  return out;
}
