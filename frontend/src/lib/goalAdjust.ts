/**
 * Asking the laptop for Weekly adjust's two AI parts (P3-09, SCREENS §10.4, D-107):
 *
 * - `adjust_note`: a kind note about the week, from numbers the laptop computes in SQL, and up
 *   to three one-offs proposed for next week;
 * - `lighten_week`: a specific lighter version of the weekly targets when the hours free next
 *   week are fewer than the plan's.
 *
 * Both jobs write nothing. The screen shows what they return, and one tap writes the plan's next
 * version on the device (`adjustGoal`, offline). Each ask syncs first, so the laptop counts the
 * week as the device has it. The job's id is kept for the session, so coming back to the screen
 * reads the same answer instead of asking again.
 */

import { useQuery } from "@tanstack/react-query";

import type { components } from "./api-types";
import { apiJson, jsonBody } from "./http";
import { getSyncEngine } from "./sync";

export type AdjustNoteJob = components["schemas"]["AdjustNoteJobOut"];
export type LightenJob = components["schemas"]["LightenJobOut"];
export type LighterTarget = components["schemas"]["LighterTarget"];
export type NextOnce = components["schemas"]["NextOnce"];

export const ADJUST_POLL_MS = 1500;

type Sync = () => Promise<void>;
const syncNow: Sync = () => getSyncEngine().syncNow();

export async function askAdjustNote(goalId: string, weekStart: string, sync: Sync = syncNow): Promise<AdjustNoteJob> {
  await sync();
  return apiJson<AdjustNoteJob>(`/api/goals/${goalId}/adjust-note`, jsonBody({ week_start: weekStart }));
}

export async function askLighten(goalId: string, freeMinutes: number, sync: Sync = syncNow): Promise<LightenJob> {
  await sync();
  return apiJson<LightenJob>(`/api/goals/${goalId}/lighten`, jsonBody({ free_minutes: Math.round(freeMinutes) }));
}

export const isWaiting = (job: { status: string } | undefined) =>
  !job || job.status === "queued" || job.status === "running";

/** Done with an answer (not skipped, failed or parked). */
export const answered = (job: { status: string; skipped?: string | null } | undefined) =>
  !!job && job.status === "done" && !job.skipped;

/** Finished without an answer. */
export const unanswered = (job: { status: string; skipped?: string | null } | undefined) =>
  !!job && !isWaiting(job) && !answered(job);

function useJob<T extends { status: string }>(kind: string, path: string, jobId: string | null): T | undefined {
  return useQuery({
    queryKey: [kind, jobId],
    queryFn: () => apiJson<T>(`${path}/${jobId}`),
    enabled: jobId !== null,
    refetchInterval: (q) => (isWaiting(q.state.data) ? ADJUST_POLL_MS : false),
    retry: false,
  }).data;
}

export const useAdjustNoteJob = (jobId: string | null) =>
  useJob<AdjustNoteJob>("goal-adjust-note", "/api/goals/adjust-note", jobId);

export const useLightenJob = (jobId: string | null) => useJob<LightenJob>("goal-lighten", "/api/goals/lighten", jobId);

// ---------------------------------------------------------------- the job ids, for the session

const key = (kind: string, goalId: string, part: string | number) => `spark.adjust.${kind}.${goalId}.${part}`;

export function rememberedJob(
  kind: "note" | "lighten",
  goalId: string,
  part: string | number,
  storage: Pick<Storage, "getItem"> = sessionStorage,
): string | null {
  return storage.getItem(key(kind, goalId, part));
}

export function rememberJob(
  kind: "note" | "lighten",
  goalId: string,
  part: string | number,
  jobId: string,
  storage: Pick<Storage, "setItem"> = sessionStorage,
): void {
  storage.setItem(key(kind, goalId, part), jobId);
}
