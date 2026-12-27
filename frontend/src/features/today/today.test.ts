import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { getDB } from "../../lib/db";
import { create } from "../../lib/repo";
import type { Area, Event, Metric, Task, Tracker } from "../../lib/types";
import { AWAY_DAYS, CANNED_LINES, WELCOME_BACK, cannedLine, greetingFor, noteFor, recordOpen } from "./companion";
import {
  MAX_PANELS,
  type Rows,
  buildToday,
  completeTask,
  quickLog,
  reopenTask,
  restoreLog,
  saveLog,
  timestampFor,
} from "./data";
import { dialPoint, hasPath, pathEntries, stepFor, taskCaption, upcomingLabel } from "./helpers";

// 2026-10-19 is a Monday.
const MON = "2026-10-19";
const TUE = "2026-10-20";
const WED = "2026-10-21";
const THU = "2026-10-22";

let seq = 0;
const base = () => ({
  id: `id-${++seq}`,
  created_at: `2026-10-01T00:00:${String(seq % 60).padStart(2, "0")}.${String(seq).padStart(3, "0")}Z`,
  updated_at: "2026-10-01T00:00:00.000Z",
  deleted_at: null,
  origin_device: "web-test",
  server_seq: 0,
});

const area = (fields: Partial<Area> = {}): Area =>
  ({ ...base(), name: "Health", colour: null, icon: null, gamified: true, sort_order: seq, archived_at: null, ...fields }) as Area;
const tracker = (areaId: string, fields: Partial<Tracker> = {}): Tracker =>
  ({
    ...base(),
    area_id: areaId,
    name: `Tracker ${seq}`,
    description: null,
    cadence: "daily",
    cadence_days: null,
    sort_order: seq,
    archived_at: null,
    ...fields,
  }) as Tracker;
const metric = (trackerId: string, fields: Partial<Metric> = {}): Metric =>
  ({
    ...base(),
    tracker_id: trackerId,
    name: "Energy",
    type: "scale",
    unit: null,
    options: null,
    target: null,
    version: 1,
    supersedes: null,
    sort_order: seq,
    archived_at: null,
    ...fields,
  }) as Metric;
const log = (metricId: string, ts: string, value_num: number | null = 3): Event =>
  ({
    ...base(),
    ts,
    kind: "metric_log",
    metric_id: metricId,
    task_id: null,
    node_id: null,
    value_num,
    value_text: null,
    payload: {},
  }) as Event;
const task = (fields: Partial<Task>): Task =>
  ({
    ...base(),
    title: `Task ${seq}`,
    notes: null,
    area_id: null,
    goal_id: null,
    due_date: null,
    starts_on: null,
    rrule: null,
    est_minutes: null,
    start_time: null,
    calendar: null,
    status: "open",
    ...fields,
  }) as Task;
const done = (taskId: string, occurrence?: string): Event =>
  ({
    ...base(),
    ts: `${occurrence ?? MON}T12:00:00Z`,
    kind: "task_done",
    metric_id: null,
    task_id: taskId,
    node_id: null,
    value_num: null,
    value_text: null,
    payload: occurrence ? { occurrence_date: occurrence } : {},
  }) as Event;

const rows = (partial: Partial<Rows>): Rows => ({ areas: [], trackers: [], metrics: [], tasks: [], events: [], ...partial });
const local = (day: string, hour = 9) => new Date(`${day}T${String(hour).padStart(2, "0")}:00:00`).toISOString();

beforeEach(async () => {
  const db = getDB();
  await db.open();
  await Promise.all(db.tables.map((table) => table.clear()));
});

// ---------------------------------------------------------------- trackers

describe("trackers on Today (D-026)", () => {
  it("shows the trackers due today in builder order; the first 6 are panels", () => {
    const health = area();
    const trackers = Array.from({ length: 8 }, (_, i) => tracker(health.id, { name: `T${i + 1}` }));
    const view = buildToday(
      rows({ areas: [health], trackers, metrics: trackers.map((t) => metric(t.id)) }),
      THU,
    );
    expect(view.panels.map((t) => t.name)).toEqual(["T1", "T2", "T3", "T4", "T5", "T6"]);
    expect(view.more.map((t) => t.name)).toEqual(["T7", "T8"]);
    expect(MAX_PANELS).toBe(6);
  });

  it("weekly and chosen-day trackers only on their days; whenever trackers under Log more", () => {
    const health = area();
    const sunday = tracker(health.id, { name: "Weigh-in", cadence: "weekly", cadence_days: [7] });
    const mwf = tracker(health.id, { name: "Gym", cadence: "days", cadence_days: [1, 3, 5] });
    const whenever = tracker(health.id, { name: "Headache", cadence: "whenever" });
    const all = [sunday, mwf, whenever];
    const input = rows({ areas: [health], trackers: all, metrics: all.map((t) => metric(t.id)) });

    expect(buildToday(input, WED).panels.map((t) => t.name)).toEqual(["Gym"]);
    expect(buildToday(input, WED).more.map((t) => t.name)).toEqual(["Weigh-in", "Headache"]);
    expect(buildToday(input, THU).panels).toEqual([]);
  });

  it("follows area order first, and leaves out archived trackers, archived metrics and empty trackers", () => {
    const music = area({ name: "Music", sort_order: 2 });
    const health = area({ name: "Health", sort_order: 1 });
    const guitar = tracker(music.id, { name: "Guitar" });
    const sleep = tracker(health.id, { name: "Sleep" });
    const old = tracker(health.id, { name: "Old", archived_at: "2026-10-01T00:00:00Z" });
    const empty = tracker(health.id, { name: "Empty" });
    const view = buildToday(
      rows({
        areas: [music, health],
        trackers: [guitar, sleep, old, empty],
        metrics: [metric(guitar.id), metric(sleep.id), metric(old.id), metric(empty.id, { archived_at: "2026-10-01T00:00:00Z" })],
      }),
      THU,
    );
    expect(view.panels.map((t) => t.name)).toEqual(["Sleep", "Guitar"]);
  });

  it("carries the day's log per metric, the latest when there are two, and ignores other days", () => {
    const health = area();
    const t = tracker(health.id);
    const m = metric(t.id);
    const earlier = log(m.id, local(THU, 8), 2);
    const later = log(m.id, local(THU, 20), 4);
    const view = buildToday(
      rows({ areas: [health], trackers: [t], metrics: [m], events: [later, earlier, log(m.id, local(WED), 5)] }),
      THU,
    );
    expect(view.panels[0]!.logs[m.id]?.value_num).toBe(4);
    expect(view.panels[0]!.lastValues[m.id]).toBe(5);
  });

  it("captions consistency, with the level when the area has levels on", () => {
    const health = area();
    const t = tracker(health.id);
    const m = metric(t.id);
    const events = [MON, TUE, WED].map((d) => log(m.id, local(d)));
    // 100 XP more from ten older logs: level 1.
    for (let d = 1; d <= 10; d++) events.push(log(m.id, local(`2026-09-${String(d).padStart(2, "0")}`)));
    const input = rows({ areas: [health], trackers: [t], metrics: [m], events });

    expect(buildToday(input, THU).panels[0]!.caption).toBe("3 days this week · best run 10 · Level 1");
    const off = rows({ ...input, areas: [{ ...health, gamified: false }] });
    expect(buildToday(off, THU).panels[0]!.caption).toBe("3 days this week · best run 10");
  });

  it("history from a metric's earlier version still counts (D-005)", () => {
    const health = area();
    const t = tracker(health.id);
    const v1 = metric(t.id, { archived_at: "2026-10-20T00:00:00Z" });
    const v2 = metric(t.id, { supersedes: v1.id, version: 2 });
    const view = buildToday(
      rows({ areas: [health], trackers: [t], metrics: [v1, v2], events: [log(v1.id, local(MON)), log(v2.id, local(TUE))] }),
      THU,
    );
    expect(view.panels[0]!.caption).toBe("2 days this week · best run 2");
    expect(view.panels[0]!.metrics.map((m) => m.id)).toEqual([v2.id]);
  });

  it("nothing when there's no history yet, and proposed logs don't count", () => {
    const health = area();
    const t = tracker(health.id);
    const m = metric(t.id);
    const proposed = { ...log(m.id, local(WED)), payload: { status: "proposed" } } as Event;
    const view = buildToday(rows({ areas: [health], trackers: [t], metrics: [m], events: [proposed] }), THU);
    expect(view.panels[0]!.caption).toBe("");
  });
});

// ---------------------------------------------------------------- tasks (mirrors tasks.py)

describe("today's path (D-029, D-042)", () => {
  const MWF = "FREQ=WEEKLY;BYDAY=MO,WE,FR";

  it("a Mon/Wed/Fri task appears on those days only", () => {
    const scales = task({ title: "Practice scales", starts_on: MON, rrule: MWF });
    const shown = [MON, TUE, WED, THU].map((d) => buildToday(rows({ tasks: [scales] }), d).path.length);
    expect(shown).toEqual([1, 0, 1, 0]);
  });

  it("completing one occurrence doesn't complete the others", () => {
    const scales = task({ starts_on: MON, rrule: MWF });
    const input = rows({ tasks: [scales], events: [done(scales.id, WED)] });
    expect(buildToday(input, WED).path[0]).toMatchObject({ occurrence: WED, done: true });
    expect(buildToday(input, MON).path[0]).toMatchObject({ occurrence: MON, done: false });
  });

  it("an undone one-off task from Monday is still open on Wednesday; repeating tasks never carry over", () => {
    const bank = task({ title: "Call the bank", due_date: MON });
    const scales = task({ title: "Practice scales", starts_on: MON, rrule: MWF });
    const wednesday = buildToday(rows({ tasks: [bank, scales] }), WED);
    expect(wednesday.stillOpen.map((i) => i.task.title)).toEqual(["Call the bank"]);
    expect(buildToday(rows({ tasks: [bank, scales] }), THU).stillOpen.map((i) => i.task.title)).toEqual(["Call the bank"]);
  });

  it("a done one-off leaves Still open, but one completed during this visit stays in place", () => {
    const bank = task({ due_date: MON, status: "done" });
    expect(buildToday(rows({ tasks: [bank] }), WED).stillOpen).toEqual([]);
    const kept = buildToday(rows({ tasks: [bank] }), WED, { keepInPlace: new Set([bank.id]) });
    expect(kept.stillOpen[0]).toMatchObject({ done: true });
  });

  it("ignores future, undated, archived and deleted tasks", () => {
    const tasks = [
      task({ due_date: THU }),
      task({}),
      task({ due_date: MON, status: "archived" }),
      task({ due_date: MON, deleted_at: "2026-10-19T00:00:00Z" }),
    ];
    const view = buildToday(rows({ tasks }), WED);
    expect([view.path, view.stillOpen]).toEqual([[], []]);
  });

  it("at most one upcoming repeating task, the nearest, not one already on today's path", () => {
    const scales = task({ title: "Practice scales", starts_on: MON, rrule: MWF, est_minutes: 20 });
    const run = task({ title: "Run", starts_on: MON, rrule: "FREQ=WEEKLY;BYDAY=SA" });
    const view = buildToday(rows({ tasks: [run, scales] }), THU);
    expect(view.upcoming).toMatchObject({ task: { title: "Practice scales" }, day: "2026-10-23" });
    expect(upcomingLabel(view.upcoming!, THU)).toBe("Tomorrow · Practice scales 20 min");
    expect(buildToday(rows({ tasks: [scales] }), WED).upcoming).toBeNull();
  });

  it("names a later day by its weekday", () => {
    const run = task({ title: "Run", starts_on: MON, rrule: "FREQ=WEEKLY;BYDAY=SA" });
    expect(upcomingLabel({ task: run, day: "2026-10-24" }, THU)).toBe("Saturday · Run");
  });

  it("logging for yesterday shows yesterday's path only", () => {
    const bank = task({ due_date: MON });
    const scales = task({ starts_on: MON, rrule: MWF });
    const view = buildToday(rows({ tasks: [bank, scales] }), WED, { today: THU });
    expect(view.path.map((i) => i.task.id)).toEqual([scales.id]);
    expect([view.stillOpen, view.upcoming]).toEqual([[], null]);
  });
});

describe("calendar events on the path (P3-11)", () => {
  const calEvent = (title: string, from: string, to: string, fields: Record<string, unknown> = {}) => ({
    ...base(),
    calendar_id: "cal",
    event_id: `e${seq}`,
    title,
    all_day: false,
    starts_at: from,
    ends_at: to,
    start_date: null,
    end_date: null,
    busy: true,
    spark_task_id: null,
    ...fields,
  });
  const entries = (view: ReturnType<typeof buildToday>) =>
    pathEntries(view).map((e) => (e.kind === "task" ? `${e.open ? "open " : ""}task ${e.item.task.title}` : `event ${e.event.title}`));

  it("untimed tasks first, then timed tasks and events in time order, then Still open", () => {
    const bank = task({ title: "Call the bank", due_date: MON });
    const read = task({ title: "Read", due_date: WED });
    const practice = task({ title: "Practice", due_date: WED, start_time: "18:00:00" });
    const early = task({ title: "Stretch", due_date: WED, start_time: "07:30:00" });
    const calendar = [
      calEvent("Dentist", local(WED, 11), local(WED, 12)),
      calEvent("Dinner", local(WED, 18), local(WED, 20)),
      calEvent("Thursday thing", local(THU, 11), local(THU, 12)),
    ];
    const view = buildToday(rows({ tasks: [bank, read, practice, early], calendar }), WED);
    expect(entries(view)).toEqual([
      "task Read",
      "task Stretch",
      "event Dentist",
      "task Practice", // a task first when they start together
      "event Dinner",
      "open task Call the bank",
    ]);
    expect(hasPath(view)).toBe(true);
  });

  it("a day with only events still has a path, and all-day events sit on one line", () => {
    const calendar = [
      calEvent("Standup", local(WED, 9), local(WED, 10)),
      { ...calEvent("Holiday", "", ""), all_day: true, starts_at: null, ends_at: null, start_date: WED, end_date: THU },
    ];
    const view = buildToday(rows({ calendar }), WED);
    expect(hasPath(view)).toBe(true);
    expect(view.calendar.allDay.map((e) => e.title)).toEqual(["Holiday"]);
    expect(entries(view)).toEqual(["event Standup"]);
    expect(hasPath(buildToday(rows({}), WED))).toBe(false);
  });

  it("a timed task says its time, before its area", () => {
    const health = area({ name: "Health" });
    const run = task({ title: "Run", due_date: WED, start_time: "07:30:00", area_id: health.id });
    const bank = task({ title: "Bank", due_date: WED });
    const view = buildToday(rows({ areas: [health], tasks: [run, bank] }), WED);
    expect(view.path.map(taskCaption)).toEqual(["07:30 · Health", ""]);
  });

  it("yesterday's path shows yesterday's events", () => {
    const calendar = [calEvent("Monday call", local(MON, 15), local(MON, 16)), calEvent("Today", local(TUE, 9), local(TUE, 10))];
    const view = buildToday(rows({ calendar }), MON, { today: TUE });
    expect(entries(view)).toEqual(["event Monday call"]);
  });
});

// ---------------------------------------------------------------- writes

const outbox = () => getDB().outbox.toArray();
const event = (id: string) => getDB().events.get(id);

describe("logging (SCREENS §2.4)", () => {
  it("one log per metric per day: later saves edit it in place", async () => {
    const id = await saveLog("m1", THU, null, { value_num: 3 });
    const again = await saveLog("m1", THU, id, { value_num: 4 });
    expect(again).toBe(id);
    expect(await getDB().events.count()).toBe(1);
    expect((await event(id!))?.value_num).toBe(4);
    expect((await outbox()).map((e) => e.row_id)).toEqual([id]);
  });

  it("clearing a value tombstones the log, and Undo brings it back", async () => {
    const id = await saveLog("m1", THU, null, { value_text: "rice" });
    const before = (await event(id!)) as unknown as Event;
    await saveLog("m1", THU, id, null);
    expect((await event(id!))?.deleted_at).not.toBeNull();
    await restoreLog(before, id);
    expect(await event(id!)).toMatchObject({ deleted_at: null, value_text: "rice" });
  });

  it("Undo of a first log clears it", async () => {
    const id = await saveLog("m1", THU, null, { value_num: 1 });
    await restoreLog(null, id);
    expect((await event(id!))?.deleted_at).not.toBeNull();
  });

  it("a log for today is stamped now; a log for yesterday at its midday (backdating)", () => {
    const now = new Date(`${THU}T09:30:00`);
    expect(timestampFor(THU, now)).toBe(now.toISOString());
    expect(timestampFor(WED, now)).toBe(new Date(`${WED}T12:00:00`).toISOString());
  });

  it("the quick log saves raw text, trimmed; empty saves nothing", async () => {
    expect(await quickLog("   ")).toBeNull();
    const undo = await quickLog("  Walked to the market  ");
    const [row] = await getDB().events.toArray();
    expect(row).toMatchObject({ kind: "quick_log", value_text: "Walked to the market", metric_id: null });
    await undo!();
    expect((await event(row!.id))?.deleted_at).not.toBeNull();
  });
});

describe("completing tasks (D-042)", () => {
  async function stored(fields: Partial<Task>): Promise<Task> {
    return (await create("tasks", { ...task(fields), id: undefined })) as unknown as Task;
  }

  it("a one-off task: a task_done event, the task done, both queued; Undo reopens it", async () => {
    const bank = await stored({ due_date: MON });
    const undo = await completeTask({ task: bank, occurrence: null, done: false, areaName: null }, WED);
    const [done] = await getDB().events.toArray();
    expect(done).toMatchObject({ kind: "task_done", task_id: bank.id, payload: {} });
    expect((await getDB().tasks.get(bank.id))?.status).toBe("done");
    expect((await outbox()).map((e) => e.table).sort()).toEqual(["events", "tasks"]);

    await undo();
    expect((await event(done!.id))?.deleted_at).not.toBeNull();
    expect((await getDB().tasks.get(bank.id))?.status).toBe("open");
  });

  it("a repeating task: the event carries the occurrence and the task stays open", async () => {
    const scales = await stored({ starts_on: MON, rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR" });
    await completeTask({ task: scales, occurrence: WED, done: false, areaName: null }, WED);
    const [done] = await getDB().events.toArray();
    expect(done?.payload).toEqual({ occurrence_date: WED });
    expect((await getDB().tasks.get(scales.id))?.status).toBe("open");
  });

  it("reopening tombstones only that occurrence's completion", async () => {
    const scales = await stored({ starts_on: MON, rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR" });
    await completeTask({ task: scales, occurrence: MON, done: false, areaName: null }, MON);
    await completeTask({ task: scales, occurrence: WED, done: false, areaName: null }, WED);
    await reopenTask({ task: scales, occurrence: WED, done: true, areaName: null });
    const live = (await getDB().events.toArray()).filter((e) => !e.deleted_at);
    expect(live.map((e) => (e.payload as Event["payload"]).occurrence_date)).toEqual([MON]);
  });
});

// ---------------------------------------------------------------- header

describe("greeting (SCREENS §2.1)", () => {
  it.each([
    [5, "Good morning"],
    [11, "Good morning"],
    [12, "Good afternoon"],
    [16, "Good afternoon"],
    [17, "Good evening"],
    [21, "Good evening"],
    [22, "Still up"],
    [0, "Still up"],
    [4, "Still up"],
  ])("%i:00 → %s", (hour, greeting) => {
    expect(greetingFor(hour)).toBe(greeting);
  });
});

describe("companion note (D-034)", () => {
  it("a canned line, the same all day, never a number or a missed day", () => {
    expect(cannedLine(THU)).toBe(cannedLine(THU));
    for (const line of CANNED_LINES) expect(line).not.toMatch(/\d|miss|streak|overdue|behind/i);
  });

  it("welcome back after 3+ days away, for the rest of that day", async () => {
    await recordOpen(MON);
    await recordOpen("2026-10-21");
    expect(await noteFor("2026-10-21")).not.toBe(WELCOME_BACK);

    await recordOpen("2026-10-24");
    expect(AWAY_DAYS).toBe(3);
    expect(await noteFor("2026-10-24")).toBe(WELCOME_BACK);
    await recordOpen("2026-10-24");
    expect(await noteFor("2026-10-24")).toBe(WELCOME_BACK);
    await recordOpen("2026-10-25");
    expect(await noteFor("2026-10-25")).toBe(cannedLine("2026-10-25"));
  });

  it("no welcome back on the very first open", async () => {
    await recordOpen(THU);
    expect(await noteFor(THU)).toBe(cannedLine(THU));
  });
});

describe("controls", () => {
  it("a number steps by its own step, else ½ for hours and 1 otherwise", () => {
    expect(stepFor({ unit: "km", options: { step: 0.25 } })).toBe(0.25);
    expect(stepFor({ unit: "h", options: null })).toBe(0.5);
    expect(stepFor({ unit: "hours", options: null })).toBe(0.5);
    expect(stepFor({ unit: "pages", options: null })).toBe(1);
  });

  it("the dial has midnight at the bottom, noon at the top, 18:00 on the right", () => {
    const round = (p: { x: number; y: number }) => [Math.round(p.x), Math.round(p.y)];
    expect(round(dialPoint(0))).toEqual([80, 150]);
    expect(round(dialPoint(12))).toEqual([80, 10]);
    expect(round(dialPoint(18))).toEqual([150, 80]);
    expect(round(dialPoint(6))).toEqual([10, 80]);
  });
});
