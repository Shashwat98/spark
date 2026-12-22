/**
 * The laptop's AI, as the app sees it (P2-05, D-071): polled from `/api/llm/status` while
 * the laptop is reachable and this device is signed in, and fed into the connection state
 * for the status pill, AI actions and Settings' AI queue row. Laptop-only, so it's read from
 * the API, never from the device store.
 */

import type { components } from "./api-types";
import { AI_UNKNOWN, type ConnectionState, getConnection, setConnection, subscribeConnection } from "./connection";
import { apiJson } from "./http";

export type LlmStatus = components["schemas"]["LlmStatusOut"];

export const AI_POLL_MS = 10_000;

export function fetchLlmStatus(): Promise<LlmStatus> {
  return apiJson<LlmStatus>("/api/llm/status");
}

/** The connection fields for a status from the laptop. */
export function aiFields(status: LlmStatus): Partial<ConnectionState> {
  return {
    aiJobs: status.working,
    aiPaused: status.paused,
    aiAvailable: status.available,
    aiOff: status.available ? null : status.worker_running ? "ollama" : "worker",
    aiCurrent: status.current_job?.kind ?? null,
    aiProgress: status.current_job?.progress ?? null,
  };
}

const same = (a: unknown, b: unknown) =>
  a === b || (typeof a === "object" && typeof b === "object" && JSON.stringify(a) === JSON.stringify(b));

function differs(patch: Partial<ConnectionState>, state: ConnectionState): boolean {
  return (Object.keys(patch) as (keyof ConnectionState)[]).some((key) => !same(patch[key], state[key]));
}

/** Ask the laptop once, if it's reachable and this device is signed in. */
export async function refreshAi(fetchStatus: () => Promise<LlmStatus> = fetchLlmStatus): Promise<void> {
  const state = getConnection();
  let patch: Partial<ConnectionState> = AI_UNKNOWN;
  if (state.laptopReachable === true && !state.signedOut) {
    try {
      patch = aiFields(await fetchStatus());
    } catch {
      patch = AI_UNKNOWN; // the health poll and sync report the laptop itself
    }
  }
  if (differs(patch, getConnection())) setConnection(patch);
}

/**
 * Poll while the app is open, and ask at once whenever the laptop becomes reachable or this
 * device signs in, so the pill doesn't wait for the next poll. Returns a function that stops.
 */
export function watchAi(fetchStatus: () => Promise<LlmStatus> = fetchLlmStatus): () => void {
  const ready = () => getConnection().laptopReachable === true && !getConnection().signedOut;
  let wasReady = ready();
  void refreshAi(fetchStatus);
  const timer = setInterval(() => void refreshAi(fetchStatus), AI_POLL_MS);
  const unsubscribe = subscribeConnection(() => {
    const now = ready();
    if (now !== wasReady) {
      wasReady = now;
      void refreshAi(fetchStatus);
    }
  });
  return () => {
    clearInterval(timer);
    unsubscribe();
  };
}

// ---------------------------------------------------------------- words

/** What each job kind is doing, in plain verbs (D-071; composed, flagged for review). */
const JOB_LABELS: Record<string, string> = {
  ingest_node: "Reading a capture",
  map_quick_log: "Reading a quick log",
  distill_journal: "Distilling an entry",
  llm_check: "Checking the AI",
  chunk_node: "Preparing a note",
  summarise_node: "Summarising",
  embed_node: "Indexing your notes",
  link_suggest: "Finding connections",
  research_form: "Writing a research form",
  radar_fetch: "Checking new papers",
  radar_match: "Matching papers to ideas",
  propose_trackers: "Sketching trackers",
  search: "Searching your notes",
  chat_notes: "Answering from your notes",
  think_question: "Thinking of a question",
  goal_clarify: "Talking through a goal",
  plan_goal: "Drafting a plan",
  adjust_note: "Looking back at a goal's week",
  lighten_week: "Finding a lighter week",
};

export function jobLabel(kind: string, progress?: { page: number; pages: number } | null): string {
  if (progress) return `Reading page ${progress.page} of ${progress.pages}`; // a PDF (P2-09, D-066)
  return JOB_LABELS[kind] ?? "Working";
}

const OFF_WHY = {
  ollama: "Ollama isn’t running on the laptop",
  worker: "the worker isn’t running on the laptop",
} as const;

export interface AiQueueLine {
  text: string;
  /** orbit: AI working (accent); outline: paused or offline; none: idle or unknown. */
  dot: "orbit" | "outline" | "none";
}

/** Settings' AI queue row (SCREENS.md §14.1; the paused and off lines are D-071's). */
export function aiQueueLine(state: ConnectionState): AiQueueLine {
  if (state.laptopReachable === false) return { text: "Paused while the laptop is offline", dot: "outline" };
  if (state.signedOut) return { text: "Sign in to see it", dot: "none" };
  if (state.aiJobs > 0) {
    const jobs = `${state.aiJobs} ${state.aiJobs === 1 ? "job" : "jobs"}`;
    const doing = state.aiCurrent ? jobLabel(state.aiCurrent, state.aiProgress) : null;
    return { text: doing ? `${jobs} · ${doing}` : jobs, dot: "orbit" };
  }
  const why = OFF_WHY[state.aiOff ?? "ollama"];
  const paused = state.aiPaused ?? 0;
  if (paused > 0) return { text: `Paused · ${why} · ${paused} waiting`, dot: "outline" };
  if (state.aiAvailable === false) return { text: `Off · ${why}`, dot: "outline" };
  if (state.aiAvailable === true) return { text: "Idle", dot: "none" };
  return { text: "Checking…", dot: "none" };
}
