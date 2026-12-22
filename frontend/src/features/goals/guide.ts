/**
 * The goal guide's logic, kept apart from the screen so it can be tested (P3-06, SCREENS §10.2).
 *
 * Four steps: 1 the conversation (the goal is a draft), 2 the milestones, 3 the weekly
 * targets and the first week's actions, 4 the plan screen. Steps 2 and 3 are the laptop's
 * proposal (suggested nodes, P3-05); "Looks right" moves on, and which of them the person
 * has passed is remembered on this device for the session.
 */

import { WEEKDAYS } from "../track/rules";
import type { SyncRow } from "../../lib/db";
import { type Plan, type Row, currentMilestones, currentTargets, minutesEach, ruleParts } from "../../lib/goals";

type Meta = Record<string, unknown>;
export type Step = 1 | 2 | 3 | 4;
export type Passed = "none" | "milestones" | "weekly";

export const STEPS = 4;
export const metaOf = (row: SyncRow | Record<string, unknown>): Meta => ({
  ...((row.metadata as Meta | null | undefined) ?? {}),
});

export const isDraft = (goal: SyncRow) => metaOf(goal).draft === true;

/** Where the guide is: talking, the proposal's two steps, or the plan. */
export function stepOf(goal: SyncRow, passed: Passed): Step {
  if (isDraft(goal)) return 1;
  if (passed === "weekly") return 4;
  return passed === "milestones" ? 3 : 2;
}

/** The plan's live current milestones (by date) and targets, split as §10.3 lists them. */
export function proposalOf(plan: Plan) {
  const milestones = currentMilestones(plan).sort((a, b) =>
    String(metaOf(a).period_start).localeCompare(String(metaOf(b).period_start)),
  );
  const targets = currentTargets(plan);
  return {
    milestones,
    weekly: targets.filter((t) => metaOf(t).kind !== "once"),
    once: targets.filter((t) => metaOf(t).kind === "once"),
  };
}

export const hasProposal = (plan: Plan | undefined) =>
  !!plan && proposalOf(plan).milestones.length + proposalOf(plan).weekly.length > 0;

// ---------------------------------------------------------------- words

const MONTHS = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
]; // prettier-ignore

/** A milestone's month, from its first day ("2027-01-13" → "January"). */
export function monthOf(periodStart: unknown): string {
  const month = Number(String(periodStart).slice(5, 7));
  return MONTHS[month - 1] ?? "";
}

/** Minutes as the companion says them: 45 → "45 min", 90 → "1.5 h", 240 → "4 h". */
export function duration(minutes: number): string {
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.round((minutes / 60) * 10) / 10;
  return `${hours} h`;
}

/** The days a plan action repeats on ("FREQ=WEEKLY;BYDAY=MO,WE" → "Mon, Wed"). */
export function daysOf(rule: unknown): string {
  const parts = typeof rule === "string" ? ruleParts(rule) : null;
  if (!parts) return "";
  if (parts.FREQ === "DAILY") return "Every day";
  const codes = (parts.BYDAY ?? "MO").split(",");
  return WEEKDAYS.filter((d) => codes.includes(CODES[d.iso - 1]!))
    .map((d) => d.abbr)
    .join(", ");
}

const CODES = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];

/** ISO weekdays (1 = Monday) of a plan action's rule. */
export function isoDays(rule: unknown): number[] {
  const parts = typeof rule === "string" ? ruleParts(rule) : null;
  if (!parts) return [];
  if (parts.FREQ === "DAILY") return [1, 2, 3, 4, 5, 6, 7];
  return (parts.BYDAY ?? "MO")
    .split(",")
    .map((c) => CODES.indexOf(c) + 1)
    .filter((d) => d > 0)
    .sort();
}

/** The rule for these weekdays: all seven is daily. */
export function ruleFor(days: readonly number[]): string {
  const unique = [...new Set(days)].sort();
  if (unique.length === 7) return "FREQ=DAILY";
  return `FREQ=WEEKLY;BYDAY=${unique.map((d) => CODES[d - 1]).join(",")}`;
}

/** The caption under a weekly line: "1.5 h a week · Mon, Wed, Fri" or a metric target's. */
export function weeklyCaption(target: Row, metric?: Row): string {
  const m = metaOf(target);
  const minutes = Number(m.est_minutes ?? 0);
  if (m.kind === "action") {
    const each = typeof m.rrule === "string" ? minutesEach(minutes, m.rrule) : null;
    const days = daysOf(m.rrule);
    return [each ? `${duration(each)} each` : duration(minutes), days].filter(Boolean).join(" · ");
  }
  const goal = (m.target ?? {}) as Meta;
  const seconds = metric?.type === "duration";
  const value = Number(goal.value ?? 0) / (seconds ? 60 : 1);
  const unit = seconds ? "min" : String(metric?.unit ?? "");
  const way = goal.direction === "at_most" ? "At most" : "At least";
  const amount = `${way} ${Number(value.toFixed(1))}${unit ? ` ${unit}` : ""} a ${goal.per === "day" ? "day" : "week"}`;
  return minutes > 0 ? `${amount} · ${duration(minutes)} a week` : amount;
}

// ---------------------------------------------------------------- edits

/** A recurring action's metadata after editing its minutes each time and its days. */
export function editedAction(meta: Meta, each: number, days: readonly number[]): Meta {
  const unique = [...new Set(days)];
  return { ...meta, rrule: ruleFor(unique), est_minutes: Math.max(0, Math.round(each)) * unique.length };
}

// ---------------------------------------------------------------- the route's search

export interface GuideSearch {
  /** From the plan screen's Change something (P3-07): open with "What would you change?" asked. */
  change?: true;
}

export function validateGuideSearch(search: Record<string, unknown>): GuideSearch {
  return search.change === true || search.change === "1" || search.change === 1 ? { change: true } : {};
}

// ---------------------------------------------------------------- passed steps

const key = (goalId: string) => `spark.guide.${goalId}`;

export function readPassed(goalId: string, storage: Pick<Storage, "getItem"> = sessionStorage): Passed {
  const value = storage.getItem(key(goalId));
  return value === "milestones" || value === "weekly" ? value : "none";
}

export function writePassed(goalId: string, passed: Passed, storage: Pick<Storage, "setItem"> = sessionStorage): void {
  storage.setItem(key(goalId), passed);
}
