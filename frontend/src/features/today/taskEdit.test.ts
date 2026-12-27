import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { getDB, type SyncRow } from "../../lib/db";
import { type DayChange, occurrenceOf, occurrencesOn, repeatLabel } from "../../lib/recurrence";
import { create } from "../../lib/repo";
import type { Task } from "../../lib/types";
import { canEvery, changesOf, draftOf, everyLabel, saveTask, skipChanges, startTime, usualChanges } from "./taskEdit";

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

describe("one occurrence, or every week (P3-14, D-114)", () => {
  const MON = "2026-12-28";
  const TUE = "2026-12-29";
  const WED = "2026-12-30";
  const run = (extra: Record<string, unknown> = {}) =>
    add({ due_date: null, starts_on: MON, rrule: "FREQ=WEEKLY;BYDAY=MO,WE", start_time: "18:00:00", est_minutes: 45, ...extra });
  const to = (day: string | null, start_time: string | null = null, est_minutes: number | null = null): DayChange => ({
    skip: day === null,
    day,
    start_time,
    est_minutes,
  });

  it("this one: only that day changes, offline, and Undo puts it back", async () => {
    const task = await run();
    await getDB().outbox.clear();
    const was = occurrenceOf(task, MON)!;
    const changes = changesOf(task, { day: TUE, time: "07:30", minutes: 45 }, was, "one")!;
    expect(changes).toEqual({ exceptions: { [MON]: to(TUE, "07:30") } });
    const undo = await saveTask(task, changes);
    const moved = (await stored(task.id)) as unknown as Task;
    expect(occurrencesOn(moved, MON)).toEqual([]);
    expect(occurrencesOn(moved, TUE).map((o) => o.time)).toEqual(["07:30"]);
    expect((await getDB().outbox.toArray()).map((e) => e.row.exceptions)).toEqual([{ [MON]: to(TUE, "07:30") }]);
    await undo();
    expect((await stored(task.id)).exceptions).toBeNull();
  });

  it("this one: moved back by hand is as usual again; nothing changed is nothing", async () => {
    const task = await run({ exceptions: { [MON]: to(TUE, "07:30") } });
    const was = occurrenceOf(task, MON)!;
    expect(changesOf(task, draftOf(task, was), was, "one")).toEqual({});
    expect(changesOf(task, { day: MON, time: "18:00", minutes: 45 }, was, "one")).toEqual({ exceptions: null });
    expect(changesOf(task, { day: "", time: "18:00", minutes: 45 }, was, "one")).toBeNull();
  });

  it("skips one, keeps the other changes, and puts one back", async () => {
    const task = await run({ exceptions: { [WED]: to(WED, "20:00") } });
    expect(skipChanges(task, MON)).toEqual({ exceptions: { [MON]: to(null), [WED]: to(WED, "20:00") } });
    expect(usualChanges(task, WED)).toEqual({ exceptions: null });
    expect(usualChanges(task, MON)).toBeNull();
  });

  it("every week: the weekday, time and length move, and stale changes go", async () => {
    const task = await run({ exceptions: { [WED]: to(WED, "20:00"), "2027-01-04": to(null) } });
    const was = occurrenceOf(task, MON)!;
    expect(changesOf(task, { day: TUE, time: "19:00", minutes: 60 }, was, "every")).toEqual({
      rrule: "FREQ=WEEKLY;BYDAY=TU,WE",
      start_time: "19:00:00",
      est_minutes: 60,
      exceptions: { [WED]: to(WED, "20:00") },
    });
  });

  it("every week: its first day moved earlier starts there", async () => {
    const task = await run({ starts_on: WED, rrule: "FREQ=WEEKLY" });
    const was = occurrenceOf(task, WED)!;
    expect(changesOf(task, { day: MON, time: "18:00", minutes: 45 }, was, "every")).toEqual({
      rrule: "FREQ=WEEKLY;BYDAY=MO",
      starts_on: MON,
    });
  });

  it("every week isn't offered for a day it already has, or a rule without weekdays", async () => {
    const mwe = await run();
    const daily = await run({ rrule: "FREQ=DAILY" });
    const second = await run({ rrule: "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO" });
    const can = (task: Task, day: string) => canEvery(task, occurrenceOf(task, MON)!, { day });
    expect([can(mwe, MON), can(mwe, TUE), can(mwe, WED)]).toEqual([true, true, false]);
    expect([can(daily, MON), can(daily, TUE)]).toEqual([true, false]);
    expect([can(second, TUE), can(second, "2027-01-05")]).toEqual([true, false]);
    expect(["FREQ=DAILY", "FREQ=WEEKLY", "FREQ=MONTHLY;BYMONTHDAY=1"].map(everyLabel)).toEqual(["Every day", "Every week", "Every month"]);
  });
});
