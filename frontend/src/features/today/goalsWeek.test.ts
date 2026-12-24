import { describe, expect, it } from "vitest";

import type { SyncRow } from "../../lib/db";
import { isSunday, weekGoals } from "./goalsWeek";

const goal = (id: string, created_at: string, metadata: Record<string, unknown>, extra: Partial<SyncRow> = {}) =>
  ({ id, type: "goal", title: `Goal ${id}`, created_at, updated_at: created_at, deleted_at: null, metadata, ...extra }) as SyncRow;

describe("Sundays on Today", () => {
  it("knows Sunday by the device's own day", () => {
    expect(isSunday("2027-01-10")).toBe(true);
    expect(isSunday("2027-01-11")).toBe(false);
  });

  it("links only running goals, oldest first", () => {
    const goals = [
      goal("b", "2026-12-02T00:00:00Z", { starts_on: "2026-12-07" }),
      goal("a", "2026-12-01T00:00:00Z", { starts_on: "2026-12-07" }),
      goal("paused", "2026-12-01T00:00:00Z", { starts_on: "2026-12-07", paused_at: "2026-12-20T00:00:00Z" }),
      goal("finished", "2026-12-01T00:00:00Z", { starts_on: "2026-12-07", finished_at: "2026-12-20T00:00:00Z" }),
      goal("unstarted", "2026-12-01T00:00:00Z", {}),
      goal("draft", "2026-12-01T00:00:00Z", { draft: true }),
      goal("gone", "2026-12-01T00:00:00Z", { starts_on: "2026-12-07" }, { deleted_at: "2026-12-20T00:00:00Z" }),
    ];
    expect(weekGoals(goals).map((g) => g.id)).toEqual(["a", "b"]);
  });
});
