import "fake-indexeddb/auto";

import { afterAll, beforeEach, describe, expect, it } from "vitest";

import { type SyncRow, getDB, setMeta } from "./db";
import cases from "./goalSlots.cases.json";
import { GOAL_GAP_KEY, type SlotItem, type World, placeSlots, planItems, planSlots } from "./goalSlots";
import { GOAL_FREE_WINDOW_KEY } from "./goalStats";
import { type Plan, adjustGoal, loadPlan, saveGiveTimes, savePlan, startGoal, taskIdFor } from "./goals";
import { newId } from "./ids";

const tz = process.env.TZ;
afterAll(() => {
  if (tz === undefined) delete process.env.TZ;
  else process.env.TZ = tz;
});

describe("the shared placement cases (goalSlots.cases.json)", () => {
  it.each(cases.place)("$name", (c) => {
    process.env.TZ = c.tz;
    const world = { window: c.window, gap: c.gap, now: new Date(c.now), events: c.events, tasks: c.tasks } as World;
    expect(placeSlots(c.items as SlotItem[], world)).toEqual(c.expect);
  });

  it("runs in more than one time zone", () => {
    process.env.TZ = "Asia/Kolkata";
    expect(new Date("2026-12-28T13:00:00Z").getHours()).toBe(18);
    expect(new Set(cases.place.map((c) => c.tz)).size).toBe(3);
  });
});

// ---------------------------------------------------------------- a plan on the device, offline

const GOAL = "0190f1a0-0000-7000-8000-0000000000b1";
const [RUN, SHOES, LINKED] = ["b2", "b3", "b4"].map((n) => `0190f1a0-0000-7000-8000-0000000000${n}`) as [string, string, string];
const TASK = "0190f1a0-0000-7000-8000-0000000000c1";
const NOW = new Date("2026-12-28T09:00:00Z"); // a Monday
const LATER = new Date("2027-01-03T17:00:00Z"); // that week's Sunday
const WINDOW = { weekdays: { start: "18:00", end: "22:00" }, weekends: { start: "10:00", end: "18:00" } };
const STAMP = "2026-12-20T09:00:00.000Z";

const sync = (id: string) => ({ id, created_at: STAMP, updated_at: STAMP, deleted_at: null, origin_device: "phone" });
const taskRow = (id: string, extra: Record<string, unknown>) =>
  ({
    ...sync(id),
    title: "A task",
    notes: null,
    area_id: null,
    goal_id: null,
    due_date: null,
    starts_on: null,
    rrule: null,
    est_minutes: 30,
    start_time: null,
    status: "open",
    ...extra,
  }) as unknown as SyncRow;
const eventRow = (id: string, starts_at: string, ends_at: string) =>
  ({ ...sync(id), title: "Event", starts_at, ends_at, all_day: false, busy: true }) as unknown as SyncRow;

const draft = (): Plan => {
  const target = (id: string, title: string, m: Record<string, unknown>) => ({
    id,
    title,
    metadata: { goal_id: GOAL, plan_version: 1, ...m },
  });
  return {
    goal: { id: GOAL, title: "Run 5 km", area_id: null, metadata: { outcome: "Run 5 km", weeks: 8, weekly_minutes: 180 } },
    milestones: [],
    targets: [
      target(RUN, "Run", { kind: "action", rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR", est_minutes: 135 }),
      target(SHOES, "Buy shoes", { kind: "once", est_minutes: 60 }),
    ],
    metrics: [],
  };
};

const taskOf = async (targetId: string) => getDB().tasks.get(await taskIdFor(targetId));

describe("a plan's times on the device", () => {
  beforeEach(async () => {
    process.env.TZ = "UTC";
    const db = getDB();
    await Promise.all(
      [db.nodes, db.edges, db.tasks, db.events, db.outbox, db.calendar_events, db.meta].map((t) => t.clear()),
    );
    await setMeta(db, GOAL_FREE_WINDOW_KEY, WINDOW);
  });

  it("Start gives the tasks times around the events this device last had", async () => {
    // Monday evening is taken from 18:30; Wednesday until 18:20.
    await getDB().calendar_events.bulkPut([
      eventRow("e1", "2026-12-28T18:30:00Z", "2026-12-28T19:15:00Z"),
      eventRow("e2", "2026-12-30T17:00:00Z", "2026-12-30T18:20:00Z"),
    ]);
    await savePlan(draft());
    await startGoal(GOAL, NOW);
    expect(await taskOf(RUN)).toMatchObject({ start_time: "19:30:00", rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR", est_minutes: 45 });
    expect(await taskOf(SHOES)).toMatchObject({ start_time: "18:00:00", due_date: "2026-12-29" });
    const run = (await loadPlan(GOAL)).targets.find((t) => t.id === RUN)!;
    expect(run.metadata).toMatchObject({ start_time: "19:30" });
  });

  it("another goal's times and timed tasks are kept clear, by the gap that's set", async () => {
    await getDB().tasks.put(
      taskRow(TASK, { starts_on: "2026-12-01", rrule: "FREQ=WEEKLY;BYDAY=FR", start_time: "18:00:00", est_minutes: 60, goal_id: newId() }),
    );
    await setMeta(getDB(), GOAL_GAP_KEY, 30);
    await savePlan(draft());
    expect((await planSlots(await loadPlan(GOAL), NOW)).slots[RUN]).toMatchObject({ start_time: "19:30" });
  });

  it("without a free window the plan starts untimed, as before", async () => {
    await setMeta(getDB(), GOAL_FREE_WINDOW_KEY, null);
    await savePlan(draft());
    expect(await planSlots(await loadPlan(GOAL), NOW)).toMatchObject({ slots: {}, hasWindow: false, on: true });
    await startGoal(GOAL, NOW);
    expect(await taskOf(RUN)).toMatchObject({ start_time: null });
    expect(await taskOf(SHOES)).toMatchObject({ start_time: null, due_date: "2026-12-28" });
  });

  it("Give these times in my week off leaves everything untimed, a set time too", async () => {
    const plan = draft();
    Object.assign(plan.targets[0]!.metadata as object, { start_time: "07:00" });
    await savePlan(plan);
    await saveGiveTimes(GOAL, false);
    expect(await planSlots(await loadPlan(GOAL), NOW)).toMatchObject({ slots: {}, untimed: [], on: false });
    await startGoal(GOAL, NOW);
    expect(await taskOf(RUN)).toMatchObject({ start_time: null });
  });

  it("a time set by hand stays and a cleared one stays clear, without counting as left out", async () => {
    const plan = draft();
    Object.assign(plan.targets[0]!.metadata as object, { start_time: "07:00" });
    Object.assign(plan.targets[1]!.metadata as object, { no_time: true });
    await savePlan(plan);
    const placed = await planSlots(await loadPlan(GOAL), NOW);
    expect(placed).toMatchObject({ slots: { [RUN]: { start_time: "07:00" } }, untimed: [] });
    await startGoal(GOAL, NOW);
    expect(await taskOf(RUN)).toMatchObject({ start_time: "07:00:00" });
    expect(await taskOf(SHOES)).toMatchObject({ start_time: null });
  });

  it("what doesn't fit is counted and starts untimed", async () => {
    const plan = draft();
    Object.assign(plan.targets[1]!.metadata as object, { est_minutes: 540 });
    await savePlan(plan);
    expect((await planSlots(await loadPlan(GOAL), NOW)).untimed).toEqual([SHOES]);
    await startGoal(GOAL, NOW);
    expect(await taskOf(SHOES)).toMatchObject({ start_time: null });
  });

  it("an existing task keeps its time; one with only a date gets a time on that date", async () => {
    const plan = draft();
    plan.targets.push({ id: LINKED, title: "Stretch", metadata: { goal_id: GOAL, plan_version: 1, kind: "once", est_minutes: 30, task_id: TASK } });
    await getDB().tasks.put(taskRow(TASK, { due_date: "2027-01-06" }));
    await savePlan(plan);
    // a Wednesday: after Run, which has 18:00
    expect((await planSlots(await loadPlan(GOAL), NOW)).slots[LINKED]).toEqual({ start_time: "19:00", due_date: "2027-01-06" });
    await getDB().tasks.update(TASK, { start_time: "08:15:00" });
    expect(planItems(await loadPlan(GOAL), "2026-12-28").map((i) => i.id)).toEqual([RUN, SHOES]);
    await startGoal(GOAL, NOW);
    expect(await getDB().tasks.get(TASK)).toMatchObject({ start_time: "08:15:00", due_date: "2027-01-06", goal_id: GOAL });
  });

  it("a day chosen before a late Start, and gone by, is chosen again", async () => {
    const plan = draft();
    Object.assign(plan.targets[1]!.metadata as object, { start_time: "18:00", due_date: "2026-12-20" });
    await savePlan(plan);
    await startGoal(GOAL, NOW);
    const task = (await taskOf(SHOES))!;
    expect(String(task.due_date) >= "2026-12-28").toBe(true);
  });

  it("Weekly adjust keeps slots, places new and carried one-offs, and Undo puts all back", async () => {
    await savePlan(draft());
    await startGoal(GOAL, NOW);
    const before = await taskOf(SHOES);
    // Next Monday evening is taken, so nothing lands there.
    await getDB().calendar_events.put(eventRow("e1", "2027-01-04T17:00:00Z", "2027-01-04T22:00:00Z"));
    const fresh = newId();
    const undo = await adjustGoal(
      GOAL,
      [
        { id: RUN, metadata: { est_minutes: 90, full: { est_minutes: 135, rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR" } } },
        { id: SHOES, metadata: { due_date: "2027-01-04" } },
        { id: fresh, title: "Plan a route", metadata: { kind: "once", due_date: "2027-01-04", est_minutes: 30 } },
      ],
      LATER,
    );
    expect(await taskOf(RUN)).toMatchObject({ start_time: "18:00:00", rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR", est_minutes: 30 });
    expect(await taskOf(SHOES)).toMatchObject({ start_time: "18:00:00", due_date: "2027-01-05" });
    expect(await taskOf(fresh)).toMatchObject({ start_time: "18:00:00", due_date: "2027-01-07" });
    const { applyOps } = await import("./repo");
    await applyOps(undo);
    expect(await taskOf(SHOES)).toMatchObject({ start_time: before!.start_time, due_date: before!.due_date });
  });
});
