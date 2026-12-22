/**
 * Asking the laptop for a goal's plan (P3-05, SCREENS §10.3, D-103). Once the conversation
 * has made the goal whole (P3-04), the app syncs it and asks; the `plan_goal` job writes the
 * proposal as suggested milestones and targets, which arrive here by sync, and notes it on
 * the goal (`metadata.proposal`). **Trim it** asks again with `trim`, and the laptop reads
 * the proposal as the person left it, edits included. Editing and starting the plan stay on
 * the device (`lib/goals.ts`), offline.
 */

import { useQuery } from "@tanstack/react-query";

import type { components } from "./api-types";
import type { SyncRow } from "./db";
import { apiJson, jsonBody } from "./http";
import { getSyncEngine } from "./sync";

export type PlanJob = components["schemas"]["PlanJobOut"];

export interface Proposal {
  jobId: string;
  plannedMinutes: number;
  /** a trim the person asked for (Trim it) */
  trim: boolean;
  /** made lighter once on its own before it was shown (D-095) */
  trimmed: boolean;
  overBudget: boolean;
}

export const PLAN_POLL_MS = 1500;

/**
 * Ask for the goal's plan (or, with `trim`, a lighter one). Syncs first, so the laptop has the
 * goal as it is now and the person's edits to the proposal. Needs the laptop.
 */
export async function askPlan(
  goalId: string,
  {
    trim = false,
    note = null,
    sync = () => getSyncEngine().syncNow(),
  }: { trim?: boolean; note?: string | null; sync?: () => Promise<void> } = {},
): Promise<PlanJob> {
  await sync();
  const clean = note?.trim() || null; // "Change": what they'd like changed (D-104)
  return apiJson<PlanJob>(`/api/goals/${goalId}/plan`, jsonBody(clean ? { trim, note: clean } : { trim }));
}

export function readPlan(jobId: string): Promise<PlanJob> {
  return apiJson<PlanJob>(`/api/goals/plan/${jobId}`);
}

export const isPlanWaiting = (job: PlanJob | undefined) =>
  !job || job.status === "queued" || job.status === "running";

/** Poll a plan job until it's done (the nodes then come with the next sync). */
export function usePlanJob(jobId: string | null): PlanJob | undefined {
  const query = useQuery({
    queryKey: ["goal-plan", jobId],
    queryFn: () => readPlan(jobId!),
    enabled: jobId !== null,
    refetchInterval: (q) => (isPlanWaiting(q.state.data) ? PLAN_POLL_MS : false),
    retry: false,
  });
  return query.data;
}

/** The laptop's note of the latest proposal on a goal, or null before there is one. */
export function proposalOf(goal: SyncRow): Proposal | null {
  const raw = (goal.metadata as Record<string, unknown> | null | undefined)?.proposal as
    | Record<string, unknown>
    | undefined;
  if (!raw || typeof raw.job_id !== "string") return null;
  return {
    jobId: raw.job_id,
    plannedMinutes: Number(raw.planned_minutes ?? 0),
    trim: raw.trim === true,
    trimmed: raw.trimmed === true,
    overBudget: raw.over_budget === true,
  };
}

/** Has the proposal from this job reached the device yet? */
export const arrived = (goal: SyncRow, jobId: string): boolean => proposalOf(goal)?.jobId === jobId;
