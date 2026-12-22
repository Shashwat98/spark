/**
 * The goal conversation on the device (P3-04, SCREENS §10.2, D-102). A new goal starts as a
 * draft goal node; its conversation lives in `metadata.clarify`, written here through the
 * repository layer, so leaving and coming back resumes it, on any device after sync. Each
 * next question is a `goal_clarify` job on the laptop that the app polls, like Think with me
 * (D-085); the laptop never writes the draft. When the conversation is done, the draft
 * becomes a whole goal (still not started: P3-05 proposes its plan).
 */

import { useQuery } from "@tanstack/react-query";

import type { components } from "./api-types";
import { type SparkDB, type SyncRow, getDB } from "./db";
import { MAX_QUESTIONS, goalValid } from "./goals";
import { apiJson, jsonBody } from "./http";
import { create, update } from "./repo";

export type ClarifyJob = components["schemas"]["ClarifyJobOut"];
export type Asks = "outcome" | "timeframe" | "why" | "weekly_hours" | "week_total";

export interface ClarifyTurn {
  question: string;
  asks: Asks;
  replies: string[];
  /** null until answered; "" when skipped. */
  answer: string | null;
}

export interface Clarify {
  turns: ClarifyTurn[];
  done: boolean;
}

type Meta = Record<string, unknown>;

export const NEW_GOAL_TITLE = "New goal";
export const TURN_POLL_MS = 1000;

const metaOf = (row: SyncRow): Meta => ({ ...((row.metadata as Meta | null | undefined) ?? {}) });

async function draftGoal(goalId: string, db: SparkDB): Promise<SyncRow> {
  const goal = await db.nodes.get(goalId);
  if (!goal || goal.deleted_at || goal.type !== "goal") throw new Error(`Goal ${goalId} isn't on this device`);
  return goal;
}

/** The conversation so far (empty for a goal that never had one). */
export async function conversation(goalId: string, db: SparkDB = getDB()): Promise<Clarify> {
  const clarify = metaOf(await draftGoal(goalId, db)).clarify as Partial<Clarify> | undefined;
  return { turns: clarify?.turns ?? [], done: clarify?.done ?? false };
}

async function writeClarify(goal: SyncRow, clarify: Clarify, extra: Meta, db: SparkDB): Promise<SyncRow> {
  const metadata = { ...metaOf(goal), clarify, ...extra };
  if (!goalValid(metadata)) throw new Error("That goal wouldn't be valid");
  return update("nodes", goal.id, { metadata }, db);
}

/** + New goal: a draft goal with an empty conversation, offline like any capture. */
export async function startDraftGoal(db: SparkDB = getDB()): Promise<SyncRow> {
  return create(
    "nodes",
    {
      type: "goal",
      title: NEW_GOAL_TITLE,
      body: null,
      status: "active",
      area_id: null,
      private: false,
      source_url: null,
      metadata: { draft: true, clarify: { turns: [], done: false } },
    },
    db,
  );
}

/** The companion's next question, as the job gave it, waiting for an answer. */
export async function addQuestion(
  goalId: string,
  turn: Pick<ClarifyTurn, "question" | "asks" | "replies">,
  db: SparkDB = getDB(),
): Promise<SyncRow> {
  const goal = await draftGoal(goalId, db);
  const { turns, done } = await conversation(goalId, db);
  if (done || turns.length >= MAX_QUESTIONS) throw new Error("The conversation is over");
  if (turns.length && turns[turns.length - 1]!.answer === null) throw new Error("The last question isn't answered yet");
  return writeClarify(goal, { turns: [...turns, { ...turn, answer: null }], done }, {}, db);
}

/** Answer the latest question ("" skips it). */
export async function answer(goalId: string, text: string, db: SparkDB = getDB()): Promise<SyncRow> {
  const goal = await draftGoal(goalId, db);
  const { turns, done } = await conversation(goalId, db);
  const last = turns[turns.length - 1];
  if (!last || last.answer !== null) throw new Error("There's no question waiting");
  const answered = [...turns.slice(0, -1), { ...last, answer: text.trim().slice(0, 1000) }];
  return writeClarify(goal, { turns: answered, done }, {}, db);
}

/** What the screen does next: show the waiting question, ask the laptop, or the plan. */
export function nextStep(clarify: Clarify): "answer" | "ask" | "done" {
  if (clarify.done) return "done";
  const last = clarify.turns[clarify.turns.length - 1];
  return last && last.answer === null ? "answer" : "ask";
}

/** Ask the laptop for the next turn (needs the laptop; the answers are already saved). */
export async function askNext(goalId: string, db: SparkDB = getDB()): Promise<ClarifyJob> {
  const { turns } = await conversation(goalId, db);
  return apiJson<ClarifyJob>("/api/goals/clarify", jsonBody({ goal_id: goalId, turns }));
}

export function readTurn(jobId: string): Promise<ClarifyJob> {
  return apiJson<ClarifyJob>(`/api/goals/clarify/${jobId}`);
}

export const isWaiting = (job: ClarifyJob | undefined) => !job || job.status === "queued" || job.status === "running";

/** Poll a turn's job; the question grows while `partial`. */
export function useClarifyTurn(jobId: string | null): ClarifyJob | undefined {
  const query = useQuery({
    queryKey: ["goal-clarify", jobId],
    queryFn: () => readTurn(jobId!),
    enabled: jobId !== null,
    refetchInterval: (q) => (isWaiting(q.state.data) ? TURN_POLL_MS : false),
    retry: false,
  });
  return query.data;
}

/**
 * The conversation is done: the draft becomes a whole goal (outcome as its title, defaults
 * marked `assumed`), not started yet. Returns the week total the person gave, if they were
 * asked it, for the caller to save to Settings (`saveGoalWeekMinutes`) while the laptop is
 * reachable.
 */
export async function finishDraft(goalId: string, job: ClarifyJob, db: SparkDB = getDB()): Promise<number | null> {
  if (!job.done || !job.known) throw new Error("The conversation isn't done");
  const goal = await draftGoal(goalId, db);
  const { turns } = await conversation(goalId, db);
  const known = job.known;
  const metadata = {
    ...metaOf(goal),
    draft: false,
    clarify: { turns, done: true },
    outcome: known.outcome,
    why: known.why ?? null,
    weeks: known.weeks,
    weekly_minutes: known.weekly_minutes,
    assumed: job.assumed ?? [],
  };
  if (!goalValid(metadata)) throw new Error("That goal wouldn't be valid");
  await update(
    "nodes",
    goalId,
    { metadata, title: known.outcome ?? NEW_GOAL_TITLE, area_id: known.area_id ?? goal.area_id ?? null },
    db,
  );
  return known.week_minutes ?? null;
}
