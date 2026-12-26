import { afterAll, beforeAll, describe, expect, it } from "vitest";

import { type Block, type GridRows, buildDay, layOut, movedBy, resizedBy, slotAt } from "./calendarGrid";
import type { SyncRow } from "./db";
import type { Event, Task } from "./types";

const MON = "2026-12-28";
const TUE = "2026-12-29";
const WED = "2026-12-30";
const at = (day: string, time: string) => new Date(`${day}T${time}:00`).toISOString(); // device-local

let seq = 0;
const row = (fields: Record<string, unknown>) => ({ id: `r${++seq}`, created_at: `2026-12-01T00:00:${String(seq % 60).padStart(2, "0")}Z`, deleted_at: null, ...fields });
const task = (fields: Record<string, unknown>) =>
  row({ title: "Run", status: "open", goal_id: null, due_date: null, starts_on: null, rrule: null, start_time: null, est_minutes: null, exceptions: null, ...fields }) as unknown as Task;
const event = (title: string, from: string, to: string, fields: Record<string, unknown> = {}) =>
  row({ title, calendar_id: "home", all_day: false, starts_at: from, ends_at: to, spark_task_id: null, ...fields }) as unknown as SyncRow;
const rows = (fields: Partial<GridRows>): GridRows => ({ tasks: [], done: [], calendar: [], goals: [], calendarColours: {}, window: null, ...fields });
const seen = (blocks: Block[]) => blocks.map((b) => [b.title, b.label, b.col, b.cols]);

describe("what's on a day", () => {
  const goal = row({ type: "goal", title: "Run 5 km", metadata: { colour: "fig" } }) as unknown as SyncRow;

  it("shows events and timed tasks together, with a goal's name and colours", () => {
    const day = buildDay(
      rows({
        goals: [goal],
        calendarColours: { home: "ochre" },
        tasks: [
          task({ title: "Easy run", goal_id: goal.id, due_date: MON, start_time: "18:00:00", est_minutes: 45 }),
          task({ title: "No time", due_date: MON }),
          task({ title: "Paused", due_date: MON, start_time: "08:00:00", status: "archived" }),
          task({ title: "Tea", due_date: MON, start_time: "07:00:00", status: "done" }),
        ],
        calendar: [
          event("Dinner", at(MON, "19:00"), at(MON, "20:30")),
          event("Mine", at(MON, "18:00"), at(MON, "18:45"), { spark_task_id: "x" }),
          event("Work", at(MON, "10:00"), at(MON, "11:00"), { calendar_id: "work" }),
        ],
        window: { weekdays: { start: "18:00", end: "22:00" }, weekends: null },
      }),
      MON,
    );
    expect(day.blocks.map((b) => [b.kind, b.title, b.goal, b.colour, b.label, b.done])).toEqual([
      ["task", "Tea", null, null, "07:00–07:30", true],
      ["event", "Work", null, null, "10:00–11:00", false],
      ["task", "Easy run", "Run 5 km", "fig", "18:00–18:45", false],
      ["event", "Dinner", null, "ochre", "19:00–20:30", false],
    ]);
    expect(day.free).toEqual({ from: 1080, to: 1320 });
  });

  it("puts all-day events in the row at the top, with their colour", () => {
    const holiday = event("Holiday", "", "", { all_day: true, start_date: MON, end_date: WED });
    const built = rows({ calendar: [holiday], calendarColours: { home: "lotus" } });
    expect(buildDay(built, TUE).allDay).toEqual([{ id: holiday.id, title: "Holiday", colour: "lotus" }]);
    expect(buildDay(built, WED).allDay).toEqual([]);
  });

  it("puts a repeating task on its days, a changed one where it went, and says what's done", () => {
    const run = task({
      rrule: "FREQ=WEEKLY;BYDAY=MO,WE",
      starts_on: MON,
      start_time: "18:00:00",
      est_minutes: 45,
      exceptions: { [MON]: { skip: false, day: WED, start_time: "07:30", est_minutes: 20 } },
    });
    const done = [row({ kind: "task_done", task_id: run.id, payload: { occurrence_date: MON } })] as unknown as Event[];
    const built = rows({ tasks: [run], done });
    expect(buildDay(built, MON).blocks).toEqual([]);
    expect(buildDay(built, WED).blocks.map((b) => [b.label, b.occurrence?.original, b.done])).toEqual([
      ["07:30–07:50", MON, true],
      ["18:00–18:45", WED, false],
    ]);
  });

  it("shows a plan's proposed times from today on, before it starts", () => {
    const preview = {
      goal,
      items: [
        { id: "a", kind: "action" as const, minutes: 45, rrule: "FREQ=WEEKLY;BYDAY=MO,WE" },
        { id: "o", kind: "once" as const, minutes: 30, days: [WED] },
        { id: "none", kind: "once" as const, minutes: 30, days: [WED] },
      ],
      titles: { a: "Easy run", o: "Buy shoes", none: "No room" },
      slots: { a: { start_time: "18:00", rrule: "FREQ=WEEKLY;BYDAY=MO,WE" }, o: { start_time: "19:00", due_date: WED } },
    };
    expect(buildDay(rows({}), MON, preview, TUE).blocks).toEqual([]);
    expect(buildDay(rows({}), WED, preview, TUE).blocks.map((b) => [b.kind, b.title, b.label])).toEqual([
      ["proposal", "Easy run", "18:00–18:45"],
      ["proposal", "Buy shoes", "19:00–19:30"],
    ]);
  });
});

describe("in the device's own time zone", () => {
  const before = process.env.TZ;
  beforeAll(() => {
    process.env.TZ = "America/New_York";
  });
  afterAll(() => {
    if (before === undefined) delete process.env.TZ;
    else process.env.TZ = before;
  });

  it("puts an event on its local day at its local time, clipped at midnight", () => {
    const built = rows({ calendar: [event("Call", "2026-12-29T03:30:00Z", "2026-12-29T05:30:00Z")] });
    expect(buildDay(built, MON).blocks.map((b) => [b.from, b.to, b.label])).toEqual([[1350, 1440, "From 22:30"]]);
    expect(buildDay(built, TUE).blocks.map((b) => [b.from, b.to, b.label])).toEqual([[0, 30, "Until 00:30"]]);
  });

  it("lines up with the clock on a day the clocks change", () => {
    const built = rows({ calendar: [event("Lunch", "2026-11-01T17:00:00Z", "2026-11-01T18:00:00Z")] });
    expect(buildDay(built, "2026-11-01").blocks[0]!.from).toBe(12 * 60);
  });
});

describe("overlapping blocks", () => {
  const block = (title: string, from: number, to: number) => ({ key: title, title, from, to, label: "", col: 0, cols: 1 }) as Block;

  it("share the width only with what they overlap", () => {
    const out = layOut([block("a", 600, 720), block("b", 630, 660), block("c", 660, 700), block("d", 720, 780)]);
    expect(seen(out).map(([t, , col, cols]) => [t, col, cols])).toEqual([
      ["a", 0, 2],
      ["b", 1, 2],
      ["c", 1, 2],
      ["d", 0, 1],
    ]);
  });

  it("count a very short block as tall as it's drawn", () => {
    const out = layOut([block("a", 600, 605), block("b", 610, 640)]);
    expect(out.map((b) => [b.col, b.cols])).toEqual([[0, 2], [1, 2]]);
  });
});

describe("moving", () => {
  const place = { day: MON, from: 1085, minutes: 45 };
  it("lands on quarter hours and stays within the day", () => {
    expect(movedBy(place, 15).from).toBe(1095);
    expect(movedBy(place, 0, TUE)).toEqual({ ...place, day: TUE });
    expect(movedBy(place, 9999).from).toBe(1395);
    expect(movedBy(place, -9999).from).toBe(0);
  });
  it("resizes to a quarter hour at least, and to midnight at most", () => {
    expect(resizedBy({ ...place, from: 1080 }, 15).minutes).toBe(60);
    expect(resizedBy(place, -300).minutes).toBe(15);
    expect(resizedBy(place, 9999)).toEqual({ ...place, minutes: 355 });
  });
  it("a tap means the half hour it's in", () => {
    expect([0, 1094, 1110, 1439].map(slotAt)).toEqual([0, 1080, 1110, 1410]);
  });
});
