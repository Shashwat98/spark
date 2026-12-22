/**
 * The Goals list's logic (P3-08, SCREENS §10.1), kept apart from the screen so it can be tested.
 *
 * A goal is in one of five states: still being talked through (a draft), planned but not
 * started, running, paused, or finished. The list shows the first four at the top, in the
 * order they were made, and the finished ones under a quiet "Finished" heading, newest first
 * (the owner's choice, D-106). A running goal's line is P3-03's status line
 * ("Week 2 of 13 · 3 of 5 this week"); a paused one just says "Paused".
 */

import type { SyncRow } from "../../lib/db";
import { metaOf, monthOf } from "./guide";

export type GoalState = "draft" | "unstarted" | "running" | "paused" | "finished";

export function goalState(goal: SyncRow): GoalState {
  const m = metaOf(goal);
  if (m.draft === true) return "draft";
  if (m.finished_at != null) return "finished";
  if (m.starts_on == null) return "unstarted";
  return m.paused_at != null ? "paused" : "running";
}

/** The ⋯ menu's actions for a goal in this state (none for a plan not started or a finished goal). */
export type GoalAction = "pause" | "resume" | "finish" | "delete";

export function actionsFor(state: GoalState): GoalAction[] {
  switch (state) {
    case "running":
      return ["pause", "finish"];
    case "paused":
      return ["resume", "finish"];
    case "draft":
      return ["delete"];
    default:
      return [];
  }
}

/** "Finished in March", from `finished_at` read as a local date. */
export function finishedLine(finishedAt: unknown): string {
  if (typeof finishedAt !== "string") return "Finished";
  const d = new Date(finishedAt);
  if (Number.isNaN(d.getTime())) return "Finished";
  const local = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-01`;
  return `Finished in ${monthOf(local)}`;
}

/**
 * The muted line under a goal in the list. `status` is `weekStats(...).line` for a started
 * goal (null in a week before it starts counting).
 */
export function goalLine(goal: SyncRow, status: string | null | undefined): string {
  switch (goalState(goal)) {
    case "draft":
      return "Still talking it through";
    case "unstarted":
      return "Plan not started";
    case "paused":
      return "Paused";
    case "finished":
      return finishedLine(metaOf(goal).finished_at);
    case "running":
      return status ?? "Under way";
  }
}

/** Where a goal's row goes: drafts back to the guide, everything else to `/goals/$goalId`. */
export const opensGuide = (goal: SyncRow) => goalState(goal) === "draft";

/** The list's two groups: goals on the go (by when they were made), then finished (newest first). */
export function groupGoals(goals: readonly SyncRow[]): { current: SyncRow[]; finished: SyncRow[] } {
  const byCreated = (a: SyncRow, b: SyncRow) => a.created_at.localeCompare(b.created_at) || a.id.localeCompare(b.id);
  const finishedAt = (g: SyncRow) => String(metaOf(g).finished_at ?? "");
  // A goal archived some other way (not finished) isn't listed.
  const live = goals.filter(
    (g) => g.deleted_at == null && g.type === "goal" && (g.status !== "archived" || goalState(g) === "finished"),
  );
  return {
    current: live.filter((g) => goalState(g) !== "finished").sort(byCreated),
    finished: live
      .filter((g) => goalState(g) === "finished")
      .sort((a, b) => finishedAt(b).localeCompare(finishedAt(a)) || byCreated(a, b)),
  };
}
