import { describe, expect, it } from "vitest";

import { bestRun, consistencyCaption, daysThisWeek, dueOn, levelFor, levelLabel, xpFor } from "./stats";

// 2026-10-19 is a Monday.
const days = (...list: string[]) => new Set(list.map((d) => `2026-10-${d}`));
const daily = { cadence: "daily", cadence_days: null };
const mwf = { cadence: "days", cadence_days: [1, 3, 5] };
const weekly = { cadence: "weekly", cadence_days: [7] };

describe("due today (D-026)", () => {
  it.each([
    [daily, "2026-10-22", true],
    [mwf, "2026-10-21", true],
    [mwf, "2026-10-22", false],
    [weekly, "2026-10-25", true],
    [weekly, "2026-10-24", false],
    [{ cadence: "whenever", cadence_days: null }, "2026-10-22", false],
  ])("%o on %s → %s", (tracker, day, due) => {
    expect(dueOn(tracker, day)).toBe(due);
  });
});

describe("consistency (SCREENS §2.4, D-018)", () => {
  it("counts logged days since Monday", () => {
    expect(daysThisWeek(days("17", "18", "19", "21", "22"), "2026-10-22")).toBe(3);
  });

  it("best run is the longest stretch of consecutive days, and never resets", () => {
    const logged = days("01", "02", "03", "04", "10", "11", "21");
    expect(bestRun(logged, daily, "2026-10-22")).toBe(4);
  });

  it("for chosen days, a run follows the due days only", () => {
    // Mon 12, Wed 14, Fri 16, Mon 19 logged; Wed 21 not; the logged Tuesday doesn't count.
    expect(bestRun(days("12", "13", "14", "16", "19"), mwf, "2026-10-22")).toBe(4);
  });

  it("for weekly trackers, a run is consecutive weeks", () => {
    expect(bestRun(days("04", "11", "14", "25"), weekly, "2026-10-25")).toBe(4);
    expect(bestRun(days("04", "11", "25"), weekly, "2026-10-25")).toBe(2);
  });

  it("reads like the design, and says nothing when there's nothing to count", () => {
    expect(consistencyCaption(days("01", "02", "03", "19", "20", "22"), daily, "2026-10-22")).toBe(
      "3 days this week · best run 3",
    );
    expect(consistencyCaption(days("19"), daily, "2026-10-22")).toBe("1 day this week");
    expect(consistencyCaption(days("05", "06"), daily, "2026-10-22")).toBe("best run 2");
    expect(consistencyCaption(new Set(), daily, "2026-10-22")).toBe("");
  });

  it("never says 0 days", () => {
    expect(consistencyCaption(days("01"), daily, "2026-10-22")).not.toMatch(/\b0\b/);
  });
});

describe("XP and levels (P1-17's rule)", () => {
  it("+10 per log, +20 per task", () => {
    expect(xpFor(3, 2)).toBe(70);
  });

  it.each([
    [0, 0],
    [99, 0],
    [100, 1],
    [399, 1],
    [400, 2],
    [1600, 4],
  ])("%i XP is level %i", (xp, level) => {
    expect(levelFor(xp)).toBe(level);
  });

  it("is hidden when levels are off, or still 0", () => {
    expect(levelLabel(true, 1600)).toBe("Level 4");
    expect(levelLabel(false, 1600)).toBe("");
    expect(levelLabel(true, 50)).toBe("");
  });
});
