import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { type SyncRow, getDB } from "./db";
import {
  type Op,
  type Plan,
  type Row,
  PlanError,
  adjust,
  build,
  deleteDraftGoal,
  finish,
  finishGoal,
  loadPlan,
  pause,
  pauseGoal,
  perWeek,
  resume,
  resumeGoal,
  ruleParts,
  savePlan,
  start,
  startGoal,
  taskIdFor,
  undoOf,
  validate,
} from "./goals";
import { applyOps } from "./repo";
import cases from "./goals.cases.json";

type Case = Record<string, unknown> & { name: string; ops?: Op[]; error?: string[] };

async function outcome(run: () => Promise<Op[]> | Op[]): Promise<{ ops?: Op[]; error?: string[] }> {
  try {
    return { ops: await run() };
  } catch (e) {
    if (e instanceof PlanError) return { error: e.errors.map((x) => x.code).sort() };
    throw e;
  }
}

const expected = (c: Case) => ("error" in c ? { error: c.error } : { ops: c.ops });
const plan = (c: Case) => structuredClone(c.plan) as Plan;

describe("the shared plan cases (goals.cases.json)", () => {
  it.each(cases.per_week)("per week: $rule", ({ rule, per_week }) => {
    if (per_week === null) expect(ruleParts(rule)).toBeNull();
    else expect(perWeek(rule)).toBe(per_week);
  });

  it.each(cases.validate as Case[])("validate: $name", (c) => {
    expect(validate(plan(c)).map((e) => e.code).sort()).toEqual(c.errors);
  });

  it.each(cases.build as Case[])("build: $name", async (c) => {
    const status = c.status as "active" | "suggested";
    expect(await outcome(() => build(structuredClone(c.draft) as Plan, status))).toEqual(expected(c));
  });

  it.each(cases.start as Case[])("start: $name", async (c) => {
    expect(await outcome(() => start(plan(c), c.today as string, c.now as string))).toEqual(expected(c));
  });

  it.each(cases.pause as Case[])("pause: $name", async (c) => {
    expect(await outcome(() => pause(plan(c), c.now as string))).toEqual(expected(c));
  });

  it.each(cases.resume as Case[])("resume: $name", async (c) => {
    expect(await outcome(() => resume(plan(c), c.today as string))).toEqual(expected(c));
  });

  it.each(cases.finish as Case[])("finish: $name", async (c) => {
    expect(await outcome(() => finish(plan(c), c.now as string))).toEqual(expected(c));
  });

  it.each(cases.adjust as Case[])("adjust: $name", async (c) => {
    const targets = structuredClone(c.targets) as Row[];
    expect(await outcome(() => adjust(plan(c), targets, c.today as string, c.now as string))).toEqual(expected(c));
  });
});

// ---------------------------------------------------------------- on the device, offline

const GOAL = "0190f1a0-0000-7000-8000-000000000001";
const RUN = "0190f1a0-0000-7000-8000-000000000002";
const LOG = "0190f1a0-0000-7000-8000-000000000003";
const METRIC = "0190f1a0-0000-7000-8000-000000000010";
const T = "2026-12-20T08:00:00.000Z";
const synced = (fields: Record<string, unknown>) =>
  ({ created_at: T, updated_at: T, deleted_at: null, origin_device: "laptop", server_seq: 1, ...fields }) as SyncRow;

const draft = (): Plan => ({
  goal: {
    id: GOAL,
    title: "Run 5 km",
    area_id: null,
    metadata: { outcome: "Run 5 km", weeks: 8, weekly_minutes: 180 },
  },
  milestones: [],
  targets: [
    {
      id: RUN,
      title: "Run",
      metadata: { goal_id: GOAL, plan_version: 1, kind: "action", rrule: "FREQ=WEEKLY;BYDAY=TU,TH,SA", est_minutes: 120 },
    },
    {
      id: LOG,
      title: "Distance",
      metadata: {
        goal_id: GOAL,
        plan_version: 1,
        kind: "metric",
        metric_id: METRIC,
        target: { value: 5, per: "week", direction: "at_least" },
        est_minutes: 0,
      },
    },
  ],
  metrics: [{ id: METRIC, type: "number", target: null }],
});

describe("a plan on the device", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.nodes.clear(), db.edges.clear(), db.tasks.clear(), db.events.clear(), db.metrics.clear(), db.outbox.clear()]);
    await db.metrics.put(synced({ id: METRIC, tracker_id: "t1", name: "Distance", type: "number", unit: "km", target: null }));
  });

  it("is written by hand and started offline, all of it queued for the laptop", async () => {
    const db = getDB();
    await savePlan(draft());
    const now = new Date(2026, 11, 29, 9); // a Tuesday

    await startGoal(GOAL, now);

    const goal = (await db.nodes.get(GOAL))!;
    expect(goal.status).toBe("active");
    expect((goal.metadata as Record<string, unknown>).starts_on).toBe("2026-12-29");
    const task = (await db.tasks.get(await taskIdFor(RUN)))!;
    expect([task.rrule, task.est_minutes, task.goal_id, task.starts_on]).toEqual([
      "FREQ=WEEKLY;BYDAY=TU,TH,SA",
      40,
      GOAL,
      "2026-12-29",
    ]);
    expect((await db.metrics.get(METRIC))!.target).toEqual({ value: 5, per: "week", direction: "at_least" });
    const queued = await db.outbox.toArray();
    expect(new Set(queued.map((e) => e.table))).toEqual(new Set(["nodes", "edges", "tasks", "metrics", "events"]));
    expect(queued.find((e) => e.table === "events")!.row.kind).toBe("plan_committed");
  });

  it("starting twice changes nothing", async () => {
    await savePlan(draft());
    await startGoal(GOAL);
    const before = await getDB().outbox.count();

    expect(await startGoal(GOAL)).toEqual([]);
    expect(await getDB().outbox.count()).toBe(before);
  });

  it("pauses, resumes and finishes, putting the metric's own target back", async () => {
    const db = getDB();
    await savePlan(draft());
    await startGoal(GOAL);
    const taskId = await taskIdFor(RUN);

    await pauseGoal(GOAL);
    expect((await db.tasks.get(taskId))!.status).toBe("archived");
    expect((await db.metrics.get(METRIC))!.target).toBeNull();

    await resumeGoal(GOAL);
    expect((await db.tasks.get(taskId))!.status).toBe("open");
    expect((await db.metrics.get(METRIC))!.target).toEqual({ value: 5, per: "week", direction: "at_least" });

    await finishGoal(GOAL);
    expect((await db.nodes.get(GOAL))!.status).toBe("archived");
    expect((await db.tasks.get(taskId))!.status).toBe("archived");
    expect((await db.metrics.get(METRIC))!.target).toBeNull();
  });

  it("undoes a finish exactly, and the undo is queued like any edit (P3-08)", async () => {
    const db = getDB();
    await savePlan(draft());
    await startGoal(GOAL);
    const taskId = await taskIdFor(RUN);
    const goalBefore = (await db.nodes.get(GOAL))!;

    const undo = await finishGoal(GOAL);
    expect((await db.nodes.get(GOAL))!.status).toBe("archived");

    await applyOps(undo);

    const goal = (await db.nodes.get(GOAL))!;
    expect(goal.status).toBe("active");
    expect(goal.metadata).toEqual(goalBefore.metadata);
    expect((await db.tasks.get(taskId))!.status).toBe("open");
    expect((await db.metrics.get(METRIC))!.target).toEqual({ value: 5, per: "week", direction: "at_least" });
    const queued = (await db.outbox.toArray()).filter((e) => e.table === "nodes" && e.row.id === GOAL);
    expect(queued.at(-1)!.row.status).toBe("active"); // the laptop gets the undo too
  });

  it("undoes a pause and a resume", async () => {
    const db = getDB();
    await savePlan(draft());
    await startGoal(GOAL);
    const taskId = await taskIdFor(RUN);
    const pausedAt = async () => ((await db.nodes.get(GOAL))!.metadata as Record<string, unknown>).paused_at ?? null;

    await applyOps(await pauseGoal(GOAL));
    expect(await pausedAt()).toBeNull();
    expect((await db.tasks.get(taskId))!.status).toBe("open");

    await pauseGoal(GOAL);
    await applyOps(await resumeGoal(GOAL));
    expect(await pausedAt()).toEqual(expect.any(String));
    expect((await db.tasks.get(taskId))!.status).toBe("archived");
  });

  it("finishing a finished goal changes nothing and has nothing to undo", async () => {
    await savePlan(draft());
    await startGoal(GOAL);
    await finishGoal(GOAL);
    const before = await getDB().outbox.count();

    expect(await finishGoal(GOAL)).toEqual([]);
    expect(await getDB().outbox.count()).toBe(before);
  });

  it("an undo of a create is a tombstone", async () => {
    const undo = await undoOf([{ table: "nodes", id: GOAL, create: true, set: { title: "x" } }]);
    expect(undo).toHaveLength(1);
    expect(undo[0]!.set).toHaveProperty("deleted_at", expect.any(String));
  });

  it("reads back the plan it wrote", async () => {
    await savePlan(draft());

    const loaded = await loadPlan(GOAL);

    expect(loaded.targets.map((t) => t.title)).toEqual(["Run", "Distance"]);
    expect(loaded.metrics!.map((m) => m.id)).toEqual([METRIC]);
  });

  it("a plan that doesn't validate isn't saved", async () => {
    const bad = draft();
    (bad.targets[0]!.metadata as Record<string, unknown>).rrule = "FREQ=MONTHLY";

    await expect(savePlan(bad)).rejects.toThrow(PlanError);
    expect(await getDB().outbox.count()).toBe(0);
  });
});

describe("deleting a draft goal (P3-08)", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.nodes.clear(), db.edges.clear(), db.outbox.clear()]);
  });

  it("tombstones a draft and its links, and Undo brings them back", async () => {
    const db = getDB();
    await db.nodes.put(synced({ id: GOAL, type: "goal", title: "New goal", status: "active", metadata: { draft: true } }));
    await db.edges.put(synced({ id: RUN, src: LOG, dst: GOAL, type: "related", status: "active" }));
    await db.edges.put(synced({ id: METRIC, src: LOG, dst: RUN, type: "related", status: "active" }));

    const undo = await deleteDraftGoal(GOAL);

    expect((await db.nodes.get(GOAL))!.deleted_at).toEqual(expect.any(String));
    expect((await db.edges.get(RUN))!.deleted_at).toEqual(expect.any(String));
    expect((await db.edges.get(METRIC))!.deleted_at).toBeNull(); // not the goal's link
    expect(new Set((await db.outbox.toArray()).map((e) => e.table))).toEqual(new Set(["nodes", "edges"]));

    await applyOps(undo);
    expect((await db.nodes.get(GOAL))!.deleted_at).toBeNull();
    expect((await db.edges.get(RUN))!.deleted_at).toBeNull();
  });

  it("refuses a goal past its conversation", async () => {
    const metadata = { outcome: "Run 5 km", weeks: 8, weekly_minutes: 180 };
    await getDB().nodes.put(synced({ id: GOAL, type: "goal", title: "Run 5 km", status: "active", metadata }));

    await expect(deleteDraftGoal(GOAL)).rejects.toThrow(PlanError);
    expect(await getDB().outbox.count()).toBe(0);
  });
});
