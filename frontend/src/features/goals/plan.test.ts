import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { type SyncRow, getDB } from "../../lib/db";
import { GRAPH_TYPES, edgesByNode, localGraph } from "../../lib/graph";
import type { Fit, WeekStats } from "../../lib/goalStats";
import { goalFit } from "../../lib/goalStats";
import {
  PlanError,
  addPlanLine,
  loadPlan,
  removePlanLine,
  restoreLine,
  saveGoalFields,
  startGoal,
  taskIdFor,
} from "../../lib/goals";
import { type Rows, buildToday } from "../today/data";
import { about, editedSlot, firstSlotDay, fitWords, hours, monthsOf, newLine, slotCaption, slotsNote, weekWords } from "./plan";

const fit = (planned: number, goal: number, extra: Partial<Fit> = {}): Fit => ({
  planned_minutes: planned,
  goal_minutes: goal,
  over_minutes: Math.max(0, planned - goal),
  all_goals_minutes: planned,
  week_minutes: null,
  all_goals_over_minutes: null,
  busy_minutes: 0,
  ...extra,
});

describe("Fits your week, in words", () => {
  it("says hours to a tenth", () => {
    expect([hours(270), hours(360), hours(20), hours(0)]).toEqual(["4.5", "6", "0.3", "0"]);
  });

  it("says an amount loosely", () => {
    expect([about(20), about(50), about(60), about(100), about(120), about(150)]).toEqual([
      "about 20 minutes",
      "about an hour",
      "about an hour",
      "about 1.5 hours",
      "about 2 hours",
      "about 2.5 hours",
    ]);
  });

  it("explains the slack when the plan fits", () => {
    expect(fitWords(fit(300, 360))).toMatchObject({
      figures: "5 of 6 hours",
      fill: 300 / 360,
      over: false,
      caption: "Leaves an hour of slack, based on the hours you gave.",
      allGoals: null,
    });
    expect(fitWords(fit(330, 360)).caption).toBe("Leaves 30 minutes of slack, based on the hours you gave.");
    expect(fitWords(fit(180, 360)).caption).toBe("Leaves 3 hours of slack, based on the hours you gave.");
    expect(fitWords(fit(360, 360)).caption).toBe("Uses all the hours you gave.");
  });

  it("over budget fills the bar and offers a trim, never more than full", () => {
    expect(fitWords(fit(540, 420))).toMatchObject({
      figures: "9 of 7 hours",
      fill: 1,
      over: true,
      caption: "About 2 hours more than you have. Want me to trim it?",
    });
    expect(fitWords(fit(60, 0)).fill).toBe(1);
    expect(fitWords(fit(0, 0)).fill).toBe(0);
  });

  it("adds the all-goals line only when every goal together passes the week total (D-094)", () => {
    expect(fitWords(fit(300, 360, { all_goals_minutes: 500, week_minutes: 600, all_goals_over_minutes: 0 })).allGoals).toBeNull();
    expect(fitWords(fit(300, 360, { all_goals_minutes: 700, week_minutes: 600, all_goals_over_minutes: 100 })).allGoals).toBe(
      "With your other goals, that’s about 1.5 hours more than the 10 you have for goals each week.",
    );
  });
});

describe("the goal's months", () => {
  it("are the months its weeks touch, clipped to its span", () => {
    expect(monthsOf("2026-12-22", 8)).toEqual([
      { key: "2026-12", label: "December", start: "2026-12-22", end: "2026-12-31" },
      { key: "2027-01", label: "January", start: "2027-01-01", end: "2027-01-31" },
      { key: "2027-02", label: "February", start: "2027-02-01", end: "2027-02-15" },
    ]);
    expect(monthsOf("2027-03-01", 1)).toEqual([{ key: "2027-03", label: "March", start: "2027-03-01", end: "2027-03-07" }]);
  });
});

describe("lines written by hand", () => {
  it("make a milestone of a month, a weekly action of minutes and days, a one-off of its length", () => {
    const month = monthsOf("2026-12-22", 8)[1]!;
    expect(newLine("milestone", { title: " First 5 km ", month })).toMatchObject({
      type: "milestone",
      row: { title: "First 5 km", metadata: { period_start: "2027-01-01", period_end: "2027-01-31" } },
    });
    expect(newLine("action", { title: "Run", each: 30, days: [2, 4, 6, 4] })).toMatchObject({
      type: "target",
      row: { metadata: { kind: "action", rrule: "FREQ=WEEKLY;BYDAY=TU,TH,SA", est_minutes: 90 } },
    });
    expect(newLine("once", { title: "Buy shoes", minutes: 45 })).toMatchObject({
      type: "target",
      row: { metadata: { kind: "once", est_minutes: 45 } },
    });
  });
});

describe("a started goal in the graph", () => {
  it("shows its milestones around it, not its targets", async () => {
    const node = (id: string, type: string) =>
      ({ id, type, title: id, status: "active", deleted_at: null, metadata: {}, created_at: T, updated_at: T }) as unknown as SyncRow;
    const edge = (src: string) =>
      ({ id: `${src}>g`, src, dst: "g", type: "part_of", status: "manual", deleted_at: null, created_at: T, updated_at: T }) as unknown as SyncRow;
    const nodes = new Map(["g:goal", "m:milestone", "t:target"].map((s) => s.split(":") as [string, string]).map(([id, type]) => [id, node(id, type)]));
    const graph = localGraph("g", nodes, edgesByNode([edge("m"), edge("t")]));
    expect(graph!.first.map((n) => n.id)).toEqual(["m"]);
    expect(GRAPH_TYPES.has("milestone") && !GRAPH_TYPES.has("target")).toBe(true);
  });
});

// ---------------------------------------------------------------- on the device, offline

const GOAL = "0190f1a0-0000-7000-8000-0000000000a1";
const T = "2026-12-20T08:00:00.000Z";
const draftGoal = (): SyncRow =>
  ({
    id: GOAL,
    type: "goal",
    title: "New goal",
    body: null,
    status: "active",
    area_id: null,
    private: false,
    source_url: null,
    metadata: { draft: true, clarify: { turns: [], done: false } },
    created_at: T,
    updated_at: T,
    deleted_at: null,
    origin_device: "phone",
  }) as SyncRow;

async function todayRows(): Promise<Rows> {
  const db = getDB();
  const [areas, trackers, metrics, tasks, events] = await Promise.all([
    db.areas.toArray(),
    db.trackers.toArray(),
    db.metrics.toArray(),
    db.tasks.toArray(),
    db.events.toArray(),
  ]);
  return { areas, trackers, metrics, tasks, events } as unknown as Rows;
}

describe("Write a plan yourself", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.nodes.clear(), db.edges.clear(), db.tasks.clear(), db.events.clear(), db.outbox.clear()]);
    await db.nodes.put(draftGoal());
  });

  it("finishes the draft by hand, adds lines, starts offline, and this week's actions are on Today", async () => {
    const db = getDB();
    await saveGoalFields(GOAL, { outcome: " Run 5 km ", weeks: 8, weekly_minutes: 180 });
    const goal = (await db.nodes.get(GOAL))!;
    expect(goal.title).toBe("Run 5 km");
    expect(goal.metadata).toMatchObject({ draft: false, outcome: "Run 5 km", weeks: 8, weekly_minutes: 180 });

    const month = monthsOf("2026-12-29", 8)[1]!;
    const milestone = newLine("milestone", { title: "Run 3 km without stopping", month });
    const run = newLine("action", { title: "Run", each: 40, days: [2, 4, 6] });
    const shoes = newLine("once", { title: "Buy running shoes", minutes: 30 });
    for (const line of [milestone, run, shoes]) await addPlanLine(GOAL, line.type, line.row);

    const plan = await loadPlan(GOAL);
    expect(plan.milestones.map((m) => m.status)).toEqual(["active"]);
    expect(plan.targets.map((t) => (t.metadata as Record<string, unknown>).plan_version)).toEqual([1, 1]);
    expect((await db.edges.toArray()).every((e) => e.dst === GOAL && e.type === "part_of")).toBe(true);
    expect((await goalFit(GOAL, "2026-12-28")).planned_minutes).toBe(120);

    const tuesday = new Date(2026, 11, 29, 9);
    await startGoal(GOAL, tuesday);

    const view = buildToday(await todayRows(), "2026-12-29");
    expect(view.path.map((p) => p.task.title).sort()).toEqual(["Buy running shoes", "Run"]);
    expect((await db.tasks.get(await taskIdFor(run.row.id)))!.est_minutes).toBe(40);
    const queued = new Set((await db.outbox.toArray()).map((e) => e.table));
    expect(queued).toEqual(new Set(["nodes", "edges", "tasks", "events"]));
  });

  it("takes a line out with its link, and Undo brings both back", async () => {
    const db = getDB();
    await saveGoalFields(GOAL, { outcome: "Run 5 km", weeks: 8, weekly_minutes: 180 });
    const run = newLine("action", { title: "Run", each: 40, days: [2, 4, 6] });
    await addPlanLine(GOAL, run.type, run.row);

    await removePlanLine(GOAL, run.row.id);
    expect((await db.nodes.get(run.row.id))!.deleted_at).not.toBeNull();
    expect((await db.edges.where("src").equals(run.row.id).first())!.deleted_at).not.toBeNull();
    expect((await loadPlan(GOAL)).targets).toEqual([]);

    await restoreLine(run.row.id);
    expect((await db.nodes.get(run.row.id))!.deleted_at).toBeNull();
    expect((await db.edges.where("src").equals(run.row.id).first())!.deleted_at).toBeNull();
  });

  it("won't add to a draft, or change a plan that has started", async () => {
    const run = newLine("action", { title: "Run", each: 40, days: [2] });
    await expect(addPlanLine(GOAL, run.type, run.row)).rejects.toThrow(PlanError);

    await saveGoalFields(GOAL, { outcome: "Run 5 km", weeks: 8, weekly_minutes: 180 });
    await addPlanLine(GOAL, run.type, run.row);
    await startGoal(GOAL);
    const more = newLine("once", { title: "Stretch", minutes: 15 });
    await expect(addPlanLine(GOAL, more.type, more.row)).rejects.toThrow(PlanError);
    await expect(removePlanLine(GOAL, run.row.id)).rejects.toThrow(PlanError);
    await expect(saveGoalFields(GOAL, { outcome: "Run 10 km", weeks: 8, weekly_minutes: 180 })).rejects.toThrow(PlanError);
  });

  it("refuses goal fields that wouldn't be valid", async () => {
    await expect(saveGoalFields(GOAL, { outcome: "  ", weeks: 8, weekly_minutes: 180 })).rejects.toThrow(PlanError);
    await expect(saveGoalFields(GOAL, { outcome: "Run", weeks: 0, weekly_minutes: 180 })).rejects.toThrow(PlanError);
  });
});

describe("this week on the goal page (P3-08)", () => {
  const stats = (fields: Partial<WeekStats>): WeekStats => ({
    week_number: 2,
    weeks: 13,
    days: 7,
    planned_minutes: 270,
    done_minutes: 90,
    things: 5,
    things_done: 3,
    line: "Week 2 of 13 · 3 of 5 this week",
    items: [],
    ...fields,
  });

  it("says planned and done as SCREENS §10.4 does, with the count", () => {
    expect(weekWords(stats({}), false)).toEqual({
      figures: "4.5 h planned · about 1.5 h done",
      fill: 90 / 270,
      caption: "3 of 5 this week",
    });
  });

  it("fills no further than the planned hours", () => {
    expect(weekWords(stats({ done_minutes: 400 }), false).fill).toBe(1);
    expect(weekWords(stats({ planned_minutes: 0, done_minutes: 0, things: 0, things_done: 0 }), false)).toMatchObject({
      fill: 0,
      caption: "Nothing planned for this week.",
    });
  });

  it("says why nothing is counted, never that something was missed", () => {
    const none = { days: 0, things: 0, things_done: 0 };
    expect(weekWords(stats(none), true).caption).toBe("Paused, so nothing’s counted this week.");
    expect(weekWords(stats(none), false).caption).toBe("Nothing to count this week yet.");
    expect(weekWords(stats({ days: 3 }), true).caption).toBe("3 of 5 this week, until it was paused");
  });
});

describe("times in the week, in words and edits (P3-13)", () => {
  const action = { id: "a", metadata: { kind: "action", rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR", est_minutes: 135 } };
  const once = { id: "o", metadata: { kind: "once", est_minutes: 30 } };

  it("a slot reads as days, time, length", () => {
    expect(slotCaption(action, { start_time: "19:00", rrule: "FREQ=WEEKLY;BYDAY=TU,WE,FR" }, "2026-12-28")).toBe("Tue, Wed, Fri · 19:00 · 45 min");
    expect(slotCaption(once, { start_time: "18:00", due_date: "2026-12-29" }, "2026-12-28")).toBe("Tue 29 Dec · 18:00 · 30 min");
    expect(slotCaption(once, { start_time: "18:00", due_date: "2026-12-28" }, "2026-12-28")).toBe("Today · 18:00 · 30 min");
  });

  it("says what has no time, or that the window isn't set, and nothing otherwise", () => {
    expect(slotsNote({ on: true, hasWindow: true, untimed: ["a"] })?.text).toBe("1 action has no time yet.");
    expect(slotsNote({ on: true, hasWindow: true, untimed: ["a", "b"] })?.text).toBe("2 actions have no time yet.");
    expect(slotsNote({ on: true, hasWindow: false, untimed: ["a"] })).toMatchObject({ settings: true });
    expect(slotsNote({ on: true, hasWindow: true, untimed: [] })).toBeNull();
    expect(slotsNote({ on: false, hasWindow: false, untimed: [] })).toBeNull();
  });

  const shown = { time: "19:00", days: [2, 3, 5], day: null, auto: false }; // Spark moved Monday to Tuesday
  it("leaves the slot to Spark when only the length changed", () => {
    expect(editedSlot(action.metadata, shown, shown, 30)).toEqual({ ...action.metadata, est_minutes: 90 });
  });
  it("keeps a time the person set, on the days shown", () => {
    expect(editedSlot(action.metadata, shown, { ...shown, time: "07:00" }, 45)).toMatchObject({
      start_time: "07:00",
      rrule: "FREQ=WEEKLY;BYDAY=TU,WE,FR",
    });
  });
  it("clears a time, and gives it back to Spark", () => {
    const cleared = editedSlot(action.metadata, shown, { ...shown, time: "" }, 45);
    expect(cleared).toMatchObject({ start_time: null, no_time: true, rrule: action.metadata.rrule });
    expect(editedSlot(cleared, { ...shown, time: "" }, { ...shown, time: "", auto: true }, 45)).toMatchObject({ no_time: null });
  });
  it("a one-off's day is the person's once chosen", () => {
    const o = { time: "18:00", days: [], day: "2026-12-29", auto: false };
    expect(editedSlot(once.metadata, o, o, 30)).toEqual(once.metadata);
    expect(editedSlot(once.metadata, o, { ...o, day: "2026-12-31" }, 30)).toEqual({ ...once.metadata, due_date: "2026-12-31" });
    expect(editedSlot(once.metadata, o, { ...o, time: "20:00" }, 30)).toMatchObject({ due_date: "2026-12-29", start_time: "20:00" });
  });
});

describe("See it in your week (P3-14)", () => {
  const today = "2026-12-29"; // a Tuesday
  it("opens on the first day that has a slot, and plainly when that's today or never", () => {
    expect(firstSlotDay({ a: { start_time: "18:00", rrule: "FREQ=WEEKLY;BYDAY=MO,TH" } }, today)).toBe("2026-12-31");
    expect(firstSlotDay({ a: { start_time: "18:00", due_date: "2027-01-02" } }, today)).toBe("2027-01-02");
    expect(firstSlotDay({ a: { start_time: "18:00", rrule: "FREQ=DAILY" } }, today)).toBeNull();
    expect(firstSlotDay({}, today)).toBeNull();
  });
});
