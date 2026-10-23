import { describe, expect, it } from "vitest";

import {
  type ConnectionState,
  aiUnavailableReason,
  describeConnection,
  parseDevState,
  withDevState,
} from "./connection";

const BASE: ConnectionState = { laptopReachable: true, pending: 0, syncing: false, aiJobs: 0, problem: null };

describe("the status pill's words (SCREENS.md §15)", () => {
  it.each([
    [BASE, "Synced", "quiet", "outline"],
    [{ ...BASE, syncing: true, pending: 3 }, "Syncing 3…", "quiet", "outline"],
    [{ ...BASE, syncing: true }, "Syncing…", "quiet", "outline"],
    [{ ...BASE, laptopReachable: false, pending: 3 }, "Laptop offline · capture still works · 3 waiting to sync", "quiet", "outline"],
    [{ ...BASE, laptopReachable: false }, "Laptop offline · capture still works", "quiet", "outline"],
    [{ ...BASE, aiJobs: 1 }, "Finding connections…", "ai", "orbit"],
    [{ ...BASE, laptopReachable: null }, "Waking the laptop…", "quiet", "outline"],
    [{ ...BASE, problem: "Sync paused · 2 changes need a look" }, "Sync paused · 2 changes need a look", "attention", "outline"],
  ] as const)("%o → %s", (state, text, tone, dot) => {
    expect(describeConnection(state)).toEqual({ text, tone, dot });
  });

  it("signing in outranks everything, and links to the login page", () => {
    expect(describeConnection({ ...BASE, signedOut: true, problem: "2 changes need a look" })).toEqual({
      text: "Sign in to sync",
      tone: "attention",
      dot: "outline",
      href: "/login",
    });
  });

  it("a problem outranks being offline, and offline outranks AI work", () => {
    const offlineWithAi = { ...BASE, laptopReachable: false, aiJobs: 2 };
    expect(describeConnection(offlineWithAi).text).toMatch(/^Laptop offline/);
    expect(describeConnection({ ...offlineWithAi, problem: "Export failed" }).text).toBe("Export failed");
  });

  it("never uses guilt words", () => {
    const texts = [BASE, { ...BASE, laptopReachable: false, pending: 9 }].map((s) => describeConnection(s).text);
    for (const text of texts) expect(text).not.toMatch(/miss|overdue|fail|error/i);
  });
});

describe("AI actions", () => {
  it("need the laptop only when it's unreachable", () => {
    expect(aiUnavailableReason({ ...BASE, laptopReachable: false })).toBe("Needs the laptop");
    expect(aiUnavailableReason(BASE)).toBeNull();
    expect(aiUnavailableReason({ ...BASE, laptopReachable: null })).toBeNull();
  });
});

describe("the dev ?state= switch", () => {
  it.each(["empty", "offline", "ai-working", "ai-paused", "error"])("accepts %s", (value) => {
    expect(parseDevState(value)).toBe(value);
  });

  it("ignores anything else", () => {
    expect(parseDevState("broken")).toBeUndefined();
    expect(parseDevState(undefined)).toBeUndefined();
  });

  it.each([
    ["offline", "Laptop offline · capture still works · 3 waiting to sync"],
    ["ai-working", "Finding connections…"],
    ["ai-paused", "Synced · AI paused"],
    ["error", "Sync paused · 2 changes need a look"],
    ["empty", "Synced"],
    [undefined, "Synced"],
  ] as const)("%s shows %s", (dev, text) => {
    expect(describeConnection(withDevState(BASE, dev)).text).toBe(text);
  });
});
