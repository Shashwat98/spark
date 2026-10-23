/**
 * Connection state: is the laptop reachable, what's waiting to sync, is AI working
 * (SCREENS.md §0, D-036). Every screen shows it in the status pill.
 *
 * Reachability comes from polling `/health` (no auth). The sync engine (P1-12) feeds
 * `pending` and `syncing`; the AI fields come from `/api/llm/status` (lib/aiStatus.ts, P2-05).
 * The dev `?state=` switch overrides all of it, so each state can be screenshotted.
 */

import { useSyncExternalStore } from "react";

export interface ConnectionState {
  /** null until the first check finishes. */
  laptopReachable: boolean | null;
  /** Local changes waiting in the outbox. */
  pending: number;
  syncing: boolean;
  /** AI jobs that can run now (queued or running), for "Finding connections…". */
  aiJobs: number;
  /** AI jobs waiting because the laptop's AI is off (D-071). */
  aiPaused?: number;
  /** Can the laptop's AI run now? null until known, or while the laptop is unreachable. */
  aiAvailable?: boolean | null;
  /** Why it can't: Ollama isn't answering, or the worker isn't running. */
  aiOff?: "ollama" | "worker" | null;
  /** The kind of the job running now, for Settings' AI queue row. */
  aiCurrent?: string | null;
  /** How far it has got through a PDF ("Reading page 120 of 400", P2-09). */
  aiProgress?: { page: number; pages: number } | null;
  /** A rare system problem (sync conflict needing a look, export failed). */
  problem: string | null;
  /** The laptop answered 401: syncing needs this device to sign in (P1-13). */
  signedOut?: boolean;
  /** When the last full sync finished (ISO), for "Synced 2 min ago". */
  lastSyncedAt?: string | null;
  /** When the laptop stopped answering (ISO), for "Offline since 18:20". */
  offlineSince?: string | null;
}

export type DevState = "empty" | "offline" | "ai-working" | "ai-paused" | "error";

export const DEV_STATES: readonly DevState[] = ["empty", "offline", "ai-working", "ai-paused", "error"];

export type PillTone = "quiet" | "ai" | "attention";

export interface PillView {
  text: string;
  tone: PillTone;
  /** outline: idle or offline; orbit: AI working (the dot slowly orbits). */
  dot: "outline" | "orbit";
  /** Where tapping the pill goes, if anywhere. */
  href?: "/login";
}

const plural = (n: number, one: string, many: string) => (n === 1 ? one : many);

/** The pill's words for a state, exactly as SCREENS.md §15 writes them. */
export function describeConnection(state: ConnectionState): PillView {
  if (state.signedOut) return { text: "Sign in to sync", tone: "attention", dot: "outline", href: "/login" };
  if (state.problem) return { text: state.problem, tone: "attention", dot: "outline" };
  if (state.laptopReachable === false) {
    const waiting = state.pending > 0 ? ` · ${state.pending} waiting to sync` : "";
    return { text: `Laptop offline · capture still works${waiting}`, tone: "quiet", dot: "outline" };
  }
  if (state.laptopReachable === null) return { text: "Waking the laptop…", tone: "quiet", dot: "outline" };
  if (state.syncing) {
    const count = state.pending > 0 ? ` ${state.pending}` : "";
    return { text: `Syncing${count}…`, tone: "quiet", dot: "outline" };
  }
  if (state.aiJobs > 0) return { text: "Finding connections…", tone: "ai", dot: "orbit" };
  if ((state.aiPaused ?? 0) > 0) return { text: "Synced · AI paused", tone: "quiet", dot: "outline" };
  return { text: "Synced", tone: "quiet", dot: "outline" };
}

/** Why something that needs the laptop (sync, export, settings) can't run, or null. */
export function laptopUnavailableReason(state: ConnectionState): string | null {
  return state.laptopReachable === false ? "Needs the laptop" : null;
}

/**
 * Why an AI action can't run right now, or null when it can (SCREENS.md §15, D-071):
 * the laptop is offline, or it's reachable but its AI (Ollama or the worker) is off.
 */
export function aiUnavailableReason(state: ConnectionState): string | null {
  if (state.laptopReachable === false) return "Needs the laptop";
  if (state.aiAvailable === false) return "AI is off on the laptop";
  return null;
}

/** The AI fields while nothing is known (the laptop is offline or hasn't answered). */
export const AI_UNKNOWN = {
  aiJobs: 0,
  aiPaused: 0,
  aiAvailable: null,
  aiOff: null,
  aiCurrent: null,
  aiProgress: null,
} as const;

/** Apply the dev `?state=` switch. */
export function withDevState(state: ConnectionState, dev: DevState | undefined): ConnectionState {
  switch (dev) {
    case "offline":
      return { ...state, laptopReachable: false, syncing: false, pending: 3, problem: null, ...AI_UNKNOWN };
    case "ai-working":
      return {
        ...state,
        laptopReachable: true,
        syncing: false,
        problem: null,
        aiJobs: 2,
        aiPaused: 0,
        aiAvailable: true,
        aiOff: null,
        aiCurrent: "summarise_node",
        aiProgress: { page: 120, pages: 400 }, // a big PDF (P2-09)
      };
    case "ai-paused":
      return {
        ...state,
        laptopReachable: true,
        syncing: false,
        problem: null,
        aiJobs: 0,
        aiPaused: 4,
        aiAvailable: false,
        aiOff: "ollama",
        aiCurrent: null,
        aiProgress: null,
      };
    case "error":
      return {
        ...state,
        laptopReachable: true,
        problem: `Sync paused · 2 ${plural(2, "change needs", "changes need")} a look`,
      };
    default:
      return state;
  }
}

export function parseDevState(value: unknown): DevState | undefined {
  return DEV_STATES.includes(value as DevState) ? (value as DevState) : undefined;
}

// ---------------------------------------------------------------- the store

let current: ConnectionState = {
  laptopReachable: null,
  pending: 0,
  syncing: false,
  aiJobs: 0,
  problem: null,
};
const listeners = new Set<() => void>();

export function setConnection(patch: Partial<ConnectionState>): void {
  const next = { ...current, ...patch };
  // Remember when the laptop went quiet, and forget it when it answers again.
  if (next.laptopReachable === false && current.laptopReachable !== false) {
    next.offlineSince = new Date().toISOString();
  } else if (next.laptopReachable === true) {
    next.offlineSince = null;
  }
  current = next;
  listeners.forEach((listener) => listener());
}

export function getConnection(): ConnectionState {
  return current;
}

export function subscribeConnection(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useConnectionStore(): ConnectionState {
  return useSyncExternalStore(subscribeConnection, getConnection, getConnection);
}

// ---------------------------------------------------------------- reachability

const HEALTH_INTERVAL_MS = 30_000;
const HEALTH_TIMEOUT_MS = 4_000;

export async function checkLaptop(): Promise<boolean> {
  if (typeof navigator !== "undefined" && !navigator.onLine) return false;
  try {
    const response = await fetch("/health", {
      cache: "no-store",
      signal: AbortSignal.timeout(HEALTH_TIMEOUT_MS),
    });
    return response.ok;
  } catch {
    return false;
  }
}

/** Poll the laptop while the app is open. Returns a function that stops polling. */
export function watchLaptop(): () => void {
  let stopped = false;
  const check = async () => {
    const reachable = await checkLaptop();
    if (!stopped) setConnection({ laptopReachable: reachable });
  };
  void check();
  const timer = window.setInterval(() => void check(), HEALTH_INTERVAL_MS);
  const goneOffline = () => setConnection({ laptopReachable: false });
  const backOnline = () => void check();
  window.addEventListener("offline", goneOffline);
  window.addEventListener("online", backOnline);
  return () => {
    stopped = true;
    window.clearInterval(timer);
    window.removeEventListener("offline", goneOffline);
    window.removeEventListener("online", backOnline);
  };
}
