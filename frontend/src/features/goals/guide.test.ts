import { describe, expect, it } from "vitest";

import type { SyncRow } from "../../lib/db";
import type { Plan, Row } from "../../lib/goals";
import {
  daysOf,
  duration,
  editedAction,
  hasProposal,
  isoDays,
  monthOf,
  proposalOf,
  readPassed,
  ruleFor,
  stepOf,
  weeklyCaption,
  writePassed,
} from "./guide";

const goal = (metadata: Record<string, unknown>) =>
  ({ id: "g", type: "goal", title: "Play three songs", status: "active", metadata }) as unknown as SyncRow;
const WHOLE = { outcome: "Play three songs", weeks: 13, weekly_minutes: 240 };
const node = (id: string, type: string, metadata: Record<string, unknown>, status = "suggested"): Row => ({
  id,
  type,
  title: id,
  status,
  created_at: "2026-12-22T09:00:00Z",
  metadata: { goal_id: "g", plan_version: 1, ...metadata },
});

describe("the guide's steps", () => {
  it("talks while the goal is a draft, then shows the proposal's two steps, then the plan", () => {
    expect(stepOf(goal({ draft: true }), "none")).toBe(1);
    expect(stepOf(goal(WHOLE), "none")).toBe(2);
    expect(stepOf(goal(WHOLE), "milestones")).toBe(3);
    expect(stepOf(goal(WHOLE), "weekly")).toBe(4);
  });

  it("remembers the steps passed for this goal in the session", () => {
    const store = new Map<string, string>();
    const storage = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) };
    expect(readPassed("g", storage)).toBe("none");
    writePassed("g", "milestones", storage);
    expect(readPassed("g", storage)).toBe("milestones");
    expect(readPassed("other", storage)).toBe("none");
  });
});

describe("the proposal", () => {
  const plan: Plan = {
    goal: goal(WHOLE),
    milestones: [
      node("m2", "milestone", { period_start: "2027-02-01", period_end: "2027-02-28" }),
      node("m1", "milestone", { period_start: "2026-12-22", period_end: "2027-01-31" }),
      node("old", "milestone", { period_start: "2026-12-01", period_end: "2026-12-21" }, "archived"),
    ],
    targets: [
      node("a", "target", { kind: "action", rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR", est_minutes: 90 }),
      node("o", "target", { kind: "once", est_minutes: 20 }),
    ],
    metrics: [],
    tasks: [],
  };

  it("lists live milestones by date, weekly targets, and the first week's actions", () => {
    const parts = proposalOf(plan);
    expect(parts.milestones.map((m) => m.id)).toEqual(["m1", "m2"]);
    expect(parts.weekly.map((t) => t.id)).toEqual(["a"]);
    expect(parts.once.map((t) => t.id)).toEqual(["o"]);
    expect(hasProposal(plan)).toBe(true);
    expect(hasProposal({ ...plan, milestones: [], targets: [] })).toBe(false);
  });

  it("says a weekly line in plain words", () => {
    expect(weeklyCaption(plan.targets[0]!)).toBe("30 min each · Mon, Wed, Fri");
    const sleep = { id: "s", type: "duration", unit: null };
    const metric = node("t", "target", {
      kind: "metric",
      metric_id: "s",
      target: { value: 27000, per: "day", direction: "at_least" },
      est_minutes: 0,
    });
    expect(weeklyCaption(metric, sleep)).toBe("At least 450 min a day");
    const pages = { id: "p", type: "number", unit: "pages" };
    const reading = node("r", "target", {
      kind: "metric",
      metric_id: "p",
      target: { value: 50, per: "week", direction: "at_least" },
      est_minutes: 120,
    });
    expect(weeklyCaption(reading, pages)).toBe("At least 50 pages a week · 2 h a week");
  });
});

describe("words and edits", () => {
  it("names months, durations and days", () => {
    expect(monthOf("2027-01-13")).toBe("January");
    expect([duration(45), duration(90), duration(240)]).toEqual(["45 min", "1.5 h", "4 h"]);
    expect(daysOf("FREQ=WEEKLY;BYDAY=FR,MO")).toBe("Mon, Fri");
    expect(daysOf("FREQ=DAILY")).toBe("Every day");
    expect(isoDays("FREQ=WEEKLY;BYDAY=WE,MO")).toEqual([1, 3]);
  });

  it("rebuilds an action's rule and minutes a week from each time and its days", () => {
    expect(ruleFor([5, 1, 3])).toBe("FREQ=WEEKLY;BYDAY=MO,WE,FR");
    expect(ruleFor([1, 2, 3, 4, 5, 6, 7])).toBe("FREQ=DAILY");
    expect(editedAction({ kind: "action", rrule: "FREQ=DAILY", est_minutes: 70 }, 25, [2, 4])).toEqual({
      kind: "action",
      rrule: "FREQ=WEEKLY;BYDAY=TU,TH",
      est_minutes: 50,
    });
  });
});
