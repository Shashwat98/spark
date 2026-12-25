import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { getDB, type SyncRow } from "../../lib/db";
import { repeatLabel } from "../../lib/recurrence";
import { create } from "../../lib/repo";
import type { Task } from "../../lib/types";
import { changesOf, draftOf, saveTask, startTime } from "./taskEdit";

const fields = {
  title: "Run",
  notes: null,
  area_id: null,
  goal_id: null,
  due_date: "2026-12-24",
  starts_on: null,
  rrule: null,
  est_minutes: null,
  start_time: null,
  status: "open",
};
const add = async (extra: Record<string, unknown> = {}) => (await create("tasks", { ...fields, ...extra })) as unknown as Task;
const stored = (id: string) => getDB().tasks.get(id) as Promise<SyncRow>;

beforeEach(async () => {
  await getDB().tasks.clear();
  await getDB().outbox.clear();
});

describe("a task's day, time and length (P3-12)", () => {
  it("writes only what changed, on the device, queued for sync, and Undo puts it back", async () => {
    const task = await add();
    await getDB().outbox.clear();
    const changes = changesOf(task, { day: "2026-12-26", time: "18:05", minutes: 45 })!;
    expect(changes).toEqual({ due_date: "2026-12-26", start_time: "18:05:00", est_minutes: 45 });

    const undo = await saveTask(task, changes);
    expect(await stored(task.id)).toMatchObject(changes);
    expect((await getDB().outbox.toArray()).map((e) => [e.table, e.row.start_time])).toEqual([["tasks", "18:05:00"]]);

    await undo();
    expect(await stored(task.id)).toMatchObject({ due_date: "2026-12-24", start_time: null, est_minutes: null, title: "Run" });
  });

  it("nothing changed is nothing to save, and a one-off task needs its day", async () => {
    const task = await add({ start_time: "18:00:00", est_minutes: 30 });
    expect(changesOf(task, draftOf(task))).toEqual({});
    expect(changesOf(task, { ...draftOf(task), day: "" })).toBeNull();
    expect(changesOf(task, { ...draftOf(task), time: "" })).toEqual({ start_time: null });
  });

  it("a repeating task keeps its days", async () => {
    const task = await add({ due_date: null, starts_on: "2026-12-22", rrule: "FREQ=WEEKLY;BYDAY=TU" });
    expect(changesOf(task, { day: "2026-12-30", time: "07:00", minutes: null })).toEqual({ start_time: "07:00:00" });
  });

  it("takes whole times only", () => {
    expect(["18:00", "", "7:00", "24:00", "18:0"].map(startTime)).toEqual(["18:00:00", null, null, null, null]);
  });
});

describe("a repeat rule in words", () => {
  it.each([
    ["FREQ=DAILY", "Repeats every day"],
    ["FREQ=WEEKLY;BYDAY=WE,MO", "Repeats on Mon, Wed"],
    ["FREQ=WEEKLY;BYDAY=MO;INTERVAL=2;WKST=SU", "Repeats every 2 weeks on Mon"],
    ["FREQ=MONTHLY;BYDAY=-1FR", "Repeats every month"],
    ["FREQ=YEARLY", "Repeats every year"],
  ])("%s → %s", (rule, words) => {
    expect(repeatLabel(rule)).toBe(words);
  });
});
