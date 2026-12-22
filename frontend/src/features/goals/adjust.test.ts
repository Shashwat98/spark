import { describe, expect, it } from "vitest";

import type { Fit } from "../../lib/goalStats";
import type { LighterTarget } from "../../lib/goalAdjust";
import { type Plan, type Row, adjust } from "../../lib/goals";
import cases from "../../lib/goals.cases.json";
import { canCarry, freeDefault, fullPlan, itemState, needsLighter, nextMonday, nextTargets, progressOf } from "./adjust";

// A started plan from the shared cases: Practice scales (weekly), Guitar practice (metric),
// Pick the three songs and Restring the guitar (one-offs, both open, due 2026-12-28).
const base = (): Plan =>
  structuredClone((cases.adjust as { name: string; plan: unknown }[]).find((c) => c.name.startsWith("a lighter week"))!.plan) as Plan;

const SCALES = "00000000-0000-4000-8000-000000000005";
const GUITAR = "00000000-0000-4000-8000-000000000006";
const PICK = "00000000-0000-4000-8000-000000000007";
const RESTRING = "00000000-0000-4000-8000-000000000008";
const RESTRING_TASK = "00000000-0000-4000-8000-000000000030";

const WEEK = "2027-01-04"; // Monday; the adjust runs on Sunday the 10th
const SUNDAY = "2027-01-10";
const meta = (row: Row | undefined) => (row?.metadata ?? {}) as Record<string, unknown>;
const none = { weekStart: WEEK, carry: new Set<string>(), next: [] };

describe("planned and done", () => {
  it("says done, partly done or not started, with '2 of 3' only when partly", () => {
    expect(itemState({ things: 3, things_done: 3 })).toBe("done");
    expect(itemState({ things: 3, things_done: 2 })).toBe("partly");
    expect(itemState({ things: 3, things_done: 0 })).toBe("not_started");
    expect(progressOf({ things: 3, things_done: 2 })).toBe("2 of 3");
    expect(progressOf({ things: 3, things_done: 3 })).toBeNull();
  });

  it("offers Carry over only for a one-off not started", () => {
    expect(canCarry({ kind: "once", things: 1, things_done: 0 })).toBe(true);
    expect(canCarry({ kind: "once", things: 1, things_done: 1 })).toBe(false);
    expect(canCarry({ kind: "action", things: 3, things_done: 0 })).toBe(false);
  });
});

describe("hours free next week", () => {
  const fit = (f: Partial<Fit>): Fit => ({
    planned_minutes: 300,
    goal_minutes: 300,
    over_minutes: 0,
    all_goals_minutes: 300,
    week_minutes: null,
    all_goals_over_minutes: null,
    busy_minutes: 0,
    ...f,
  });

  it("default to the goal's own hours", () => {
    expect(freeDefault(300, fit({}))).toBe(300);
    expect(freeDefault(300, fit({ week_minutes: 600, all_goals_minutes: 500 }))).toBe(300);
  });

  it("are capped by what the other goals leave of the week", () => {
    // 480 a week for all goals; another goal takes 300 → 180 left for this one
    expect(freeDefault(300, fit({ week_minutes: 480, all_goals_minutes: 600 }))).toBe(180);
    expect(freeDefault(300, fit({ week_minutes: 200, all_goals_minutes: 900 }))).toBe(0);
  });

  it("show the lighter-week card only below the plan's hours", () => {
    expect(needsLighter(180, 300)).toBe(true);
    expect(needsLighter(300, 300)).toBe(false);
  });
});

describe("the full plan", () => {
  it("is absent until a lighter week was used", () => {
    expect(fullPlan(base())).toBeNull();
  });

  it("counts the full minutes of lightened targets and the rest as they are", () => {
    const plan = base();
    const scales = plan.targets.find((t) => t.id === SCALES)!;
    scales.metadata = { ...meta(scales), est_minutes: 60, full: { est_minutes: 90, rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR" } };
    const full = fullPlan(plan)!;
    expect(full.targets.map((t) => t.id)).toEqual([SCALES]);
    expect(full.minutes).toBe(90 + 120); // scales at full, guitar practice as is; one-offs don't count
  });
});

describe("the next version", () => {
  it("is nothing when nothing was chosen", () => {
    expect(nextTargets(base(), none)).toBeNull();
  });

  it("moves a carried one-off to next Monday, keeps the rest and adds new one-offs", async () => {
    const plan = base();
    const targets = nextTargets(plan, {
      ...none,
      carry: new Set([PICK]),
      next: [{ title: " Learn the bridge ", minutes: 25 }],
    })!;

    expect(targets.find((t) => t.id === PICK)).toEqual({ id: PICK, metadata: { due_date: nextMonday(WEEK) } });
    expect(targets.filter((t) => [SCALES, GUITAR, RESTRING].includes(t.id))).toHaveLength(3);
    const added = targets.at(-1)!;
    expect([added.title, meta(added)]).toEqual(["Learn the bridge", { kind: "once", due_date: "2027-01-11", est_minutes: 25 }]);

    const ops = await adjust(plan, targets, SUNDAY, `${SUNDAY}T20:00:00.000Z`);
    expect(ops.length).toBeGreaterThan(0);
  });

  it("leaves out a one-off done in an earlier week", () => {
    const plan = base();
    plan.tasks!.find((t) => t.id === RESTRING_TASK)!.status = "done";
    const targets = nextTargets(plan, { ...none, next: [{ title: "Learn the bridge", minutes: 25 }] })!;
    expect(targets.some((t) => t.id === RESTRING)).toBe(false);
    expect(targets.some((t) => t.id === PICK)).toBe(true); // still open: it stays
  });

  it("uses the lighter week, remembering the full shape, and the laptop's rules accept it", async () => {
    const plan = base();
    const lighter: LighterTarget[] = [
      {
        id: SCALES,
        title: "Practice scales",
        metadata: { est_minutes: 60, rrule: "FREQ=WEEKLY;BYDAY=MO,FR", full: { est_minutes: 90, rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR" } },
      } as LighterTarget,
    ];
    const targets = nextTargets(plan, { ...none, lighter })!;
    expect(meta(targets.find((t) => t.id === SCALES))).toEqual({
      est_minutes: 60,
      rrule: "FREQ=WEEKLY;BYDAY=MO,FR",
      full: { est_minutes: 90, rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR" },
    });
    expect(await adjust(plan, targets, SUNDAY, `${SUNDAY}T20:00:00.000Z`)).not.toEqual([]);
  });

  it("goes back to the full plan and forgets the full shape", () => {
    const plan = base();
    const scales = plan.targets.find((t) => t.id === SCALES)!;
    scales.metadata = { ...meta(scales), est_minutes: 60, rrule: "FREQ=WEEKLY;BYDAY=MO,FR", full: { est_minutes: 90, rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR" } };
    const targets = nextTargets(plan, { ...none, backToFull: true })!;
    expect(meta(targets.find((t) => t.id === SCALES))).toEqual({ est_minutes: 90, rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR", full: null });
    expect(targets.find((t) => t.id === GUITAR)).toEqual({ id: GUITAR });
  });
});
