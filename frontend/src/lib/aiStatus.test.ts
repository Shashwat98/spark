import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AI_POLL_MS, type LlmStatus, aiFields, aiQueueLine, jobLabel, refreshAi, watchAi } from "./aiStatus";
import {
  AI_UNKNOWN,
  type ConnectionState,
  aiUnavailableReason,
  describeConnection,
  getConnection,
  laptopUnavailableReason,
  setConnection,
  withDevState,
} from "./connection";
import { exportBlocker } from "./export";

const BASE: ConnectionState = { laptopReachable: true, pending: 0, syncing: false, aiJobs: 0, problem: null };

const STATUS: LlmStatus = {
  ollama_reachable: true,
  worker_running: true,
  available: true,
  working: 0,
  paused: 0,
  current_job: null,
  parked: 0,
};

describe("the laptop's AI status (D-071)", () => {
  it("working jobs make the pill find connections", () => {
    const state = { ...BASE, ...aiFields({ ...STATUS, working: 3, current_job: { kind: "ingest_node", started_at: null } }) };
    expect(describeConnection(state)).toEqual({ text: "Finding connections…", tone: "ai", dot: "orbit" });
    expect(aiQueueLine(state)).toEqual({ text: "3 jobs · Reading a capture", dot: "orbit" });
    expect(aiUnavailableReason(state)).toBeNull();
  });

  it("a big PDF shows the page being read (P2-09, D-066)", () => {
    const current = { kind: "summarise_node", started_at: null, progress: { page: 120, pages: 400 } };
    const state = { ...BASE, ...aiFields({ ...STATUS, working: 1, current_job: current }) };
    expect(aiQueueLine(state)).toEqual({ text: "1 job · Reading page 120 of 400", dot: "orbit" });
  });

  it("with Ollama stopped, waiting AI work pauses and AI actions say why", () => {
    const state = { ...BASE, ...aiFields({ ...STATUS, ollama_reachable: false, available: false, paused: 4 }) };
    expect(describeConnection(state)).toEqual({ text: "Synced · AI paused", tone: "quiet", dot: "outline" });
    expect(aiQueueLine(state)).toEqual({
      text: "Paused · Ollama isn’t running on the laptop · 4 waiting",
      dot: "outline",
    });
    expect(aiUnavailableReason(state)).toBe("AI is off on the laptop");
  });

  it("names the worker when it's the worker that's stopped", () => {
    const state = { ...BASE, ...aiFields({ ...STATUS, worker_running: false, available: false, paused: 1 }) };
    expect(aiQueueLine(state).text).toBe("Paused · the worker isn’t running on the laptop · 1 waiting");
  });

  it("with the AI off and nothing waiting, the pill stays plain Synced", () => {
    const state = { ...BASE, ...aiFields({ ...STATUS, ollama_reachable: false, available: false }) };
    expect(describeConnection(state).text).toBe("Synced");
    expect(aiQueueLine(state)).toEqual({ text: "Off · Ollama isn’t running on the laptop", dot: "outline" });
  });

  it("idle, checking, offline and signed out", () => {
    expect(aiQueueLine({ ...BASE, ...aiFields(STATUS) })).toEqual({ text: "Idle", dot: "none" });
    expect(aiQueueLine(BASE).text).toBe("Checking…");
    expect(aiQueueLine({ ...BASE, laptopReachable: false })).toEqual({
      text: "Paused while the laptop is offline",
      dot: "outline",
    });
    expect(aiQueueLine({ ...BASE, signedOut: true }).text).toBe("Sign in to see it");
    expect(aiQueueLine({ ...BASE, aiJobs: 1 }).text).toBe("1 job");
  });

  it("an offline laptop still reads as Needs the laptop, for AI and everything else", () => {
    const offline = { ...BASE, laptopReachable: false, aiAvailable: false };
    expect(aiUnavailableReason(offline)).toBe("Needs the laptop");
    expect(laptopUnavailableReason(offline)).toBe("Needs the laptop");
  });

  it("stopping the AI changes nothing else: sync, settings and export still run", () => {
    const aiOff = { ...BASE, aiAvailable: false, aiPaused: 2, aiOff: "ollama" as const };
    expect(laptopUnavailableReason(aiOff)).toBeNull();
    expect(exportBlocker(aiOff, { folder: "/x", last: null })).toBeNull();
  });

  it("every job kind has a plain label, and unknown kinds a neutral one", () => {
    expect(jobLabel("map_quick_log")).toBe("Reading a quick log");
    expect(jobLabel("distill_journal")).toBe("Distilling an entry");
    expect(jobLabel("something_new")).toBe("Working");
  });

  it("the ai-paused dev state looks like Ollama stopped", () => {
    const state = withDevState(BASE, "ai-paused");
    expect(describeConnection(state).text).toBe("Synced · AI paused");
    expect(aiUnavailableReason(state)).toBe("AI is off on the laptop");
  });
});

describe("polling the laptop", () => {
  beforeEach(() => {
    setConnection({ ...BASE, ...AI_UNKNOWN, signedOut: false });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("asks only while the laptop is reachable and this device is signed in", async () => {
    const fetchStatus = vi.fn(async () => ({ ...STATUS, working: 2 }));

    await refreshAi(fetchStatus);
    expect(getConnection().aiJobs).toBe(2);

    setConnection({ laptopReachable: false });
    await refreshAi(fetchStatus);
    expect(fetchStatus).toHaveBeenCalledTimes(1);
    expect(getConnection().aiJobs).toBe(0);
    expect(getConnection().aiAvailable).toBeNull();

    setConnection({ laptopReachable: true, signedOut: true });
    await refreshAi(fetchStatus);
    expect(fetchStatus).toHaveBeenCalledTimes(1);
  });

  it("a failed request forgets the AI state rather than guessing", async () => {
    setConnection(aiFields({ ...STATUS, working: 5 }));
    await refreshAi(async () => {
      throw new Error("network");
    });
    expect(getConnection().aiJobs).toBe(0);
    expect(getConnection().aiAvailable).toBeNull();
  });

  it("asks at once when the laptop becomes reachable, not at the next poll", async () => {
    vi.useFakeTimers();
    setConnection({ laptopReachable: null });
    const fetchStatus = vi.fn(async () => ({ ...STATUS, paused: 1, available: false, ollama_reachable: false }));
    const stop = watchAi(fetchStatus);
    await vi.advanceTimersByTimeAsync(0);
    expect(fetchStatus).not.toHaveBeenCalled();

    setConnection({ laptopReachable: true });
    await vi.advanceTimersByTimeAsync(0);
    expect(fetchStatus).toHaveBeenCalledTimes(1);
    expect(describeConnection(getConnection()).text).toBe("Synced · AI paused");
    stop();
  });

  it(`polls every ${AI_POLL_MS / 1000} s until stopped`, async () => {
    vi.useFakeTimers();
    const fetchStatus = vi.fn(async () => STATUS);
    const stop = watchAi(fetchStatus);
    await vi.advanceTimersByTimeAsync(AI_POLL_MS * 2);
    expect(fetchStatus).toHaveBeenCalledTimes(3);
    stop();
    await vi.advanceTimersByTimeAsync(AI_POLL_MS * 2);
    expect(fetchStatus).toHaveBeenCalledTimes(3);
  });
});
