import { afterEach, describe, expect, it, vi } from "vitest";

import type { SyncRow } from "./db";
import { arrived, askPlan, proposalOf } from "./goalPlan";

const goal = (metadata: Record<string, unknown>) =>
  ({ id: "g1", type: "goal", title: "Play three songs", metadata }) as unknown as SyncRow;

describe("asking for a plan", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("syncs first, then asks the laptop", async () => {
    const order: string[] = [];
    const fetchSpy = vi.fn(async () => {
      order.push("ask");
      return new Response(JSON.stringify({ job_id: "j", status: "queued" }), { status: 202 });
    });
    vi.stubGlobal("fetch", fetchSpy);
    const job = await askPlan("g1", {
      trim: true,
      sync: async () => {
        order.push("sync");
      },
    });
    expect(order).toEqual(["sync", "ask"]);
    const [url, init] = fetchSpy.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/goals/g1/plan");
    expect(JSON.parse(String(init.body))).toEqual({ trim: true });
    expect(job.job_id).toBe("j");
  });
});

describe("the laptop's note of a proposal", () => {
  it("is read from the goal", () => {
    const g = goal({
      outcome: "Play three songs",
      proposal: { job_id: "j2", planned_minutes: 200, trim: false, trimmed: true, over_budget: true },
    });
    expect(proposalOf(g)).toEqual({
      jobId: "j2",
      plannedMinutes: 200,
      trim: false,
      trimmed: true,
      overBudget: true,
    });
    expect(arrived(g, "j2")).toBe(true);
    expect(arrived(g, "j1")).toBe(false);
  });

  it("is null before there is one", () => {
    expect(proposalOf(goal({ outcome: "Run" }))).toBeNull();
    expect(arrived(goal({}), "j1")).toBe(false);
  });
});
