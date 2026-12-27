import "fake-indexeddb/auto";

import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";

import { calendarRows, clock, eventsOn } from "./calendarDay";
import { getDB, type SyncRow } from "./db";

const DAY = "2026-12-23";
const at = (day: string, time: string) => new Date(`${day}T${time}:00`).toISOString(); // device-local

let seq = 0;
const base = (fields: Partial<SyncRow>): SyncRow => ({
  id: `ev-${++seq}`,
  created_at: "2026-12-01T00:00:00Z",
  updated_at: "2026-12-01T00:00:00Z",
  deleted_at: null,
  origin_device: "laptop",
  server_seq: seq,
  calendar_id: "cal",
  event_id: `e${seq}`,
  busy: true,
  spark_task_id: null,
  ...fields,
});
const timed = (title: string, from: string, to: string, fields: Partial<SyncRow> = {}) =>
  base({ title, all_day: false, starts_at: from, ends_at: to, start_date: null, end_date: null, ...fields });
const allDay = (title: string, first: string, after: string, fields: Partial<SyncRow> = {}) =>
  base({ title, all_day: true, starts_at: null, ends_at: null, start_date: first, end_date: after, ...fields });

describe("the day's calendar events (P3-11)", () => {
  it("puts timed events in time order with their times", () => {
    const day = eventsOn(
      [
        timed("Lunch", at(DAY, "13:00"), at(DAY, "14:00")),
        timed("Standup", at(DAY, "09:30"), at(DAY, "09:45")),
        timed("Tomorrow", at("2026-12-24", "09:00"), at("2026-12-24", "10:00")),
      ],
      DAY,
    );
    expect(day.timed.map((e) => [e.title, e.label])).toEqual([
      ["Standup", "09:30–09:45"],
      ["Lunch", "13:00–14:00"],
    ]);
    expect(day.allDay).toEqual([]);
  });

  it("gives all-day events one line, with the end date exclusive as Google sends it", () => {
    const rows = [allDay("Christmas", "2026-12-25", "2026-12-26"), allDay("Trip", "2026-12-22", "2026-12-25")];
    expect(eventsOn(rows, DAY).allDay.map((e) => e.title)).toEqual(["Trip"]);
    expect(eventsOn(rows, "2026-12-25").allDay.map((e) => e.title)).toEqual(["Christmas"]);
    expect(eventsOn(rows, "2026-12-26").allDay).toEqual([]);
  });

  it("clips events that cross midnight, and counts a day covered end to end as all day", () => {
    const rows = [
      timed("Late", at("2026-12-22", "23:00"), at(DAY, "01:00")),
      timed("Night shift", at(DAY, "22:00"), at("2026-12-24", "06:00")),
      timed("Conference", at("2026-12-22", "08:00"), at("2026-12-24", "18:00")),
    ];
    const day = eventsOn(rows, DAY);
    expect(day.timed.map((e) => [e.title, e.label])).toEqual([
      ["Late", "Until 01:00"],
      ["Night shift", "From 22:00"],
    ]);
    expect(day.allDay.map((e) => e.title)).toEqual(["Conference"]);
    expect(day.timed[0]!.from).toBe(new Date(`${DAY}T00:00:00`).getTime());
  });

  it("leaves out tombstones and events a Spark task wrote (the task shows instead)", () => {
    const day = eventsOn(
      [
        timed("Gone", at(DAY, "10:00"), at(DAY, "11:00"), { deleted_at: "2026-12-22T00:00:00Z" }),
        timed("Practice", at(DAY, "18:00"), at(DAY, "18:30"), { spark_task_id: "task-1" }),
        timed("Kept", at(DAY, "12:00"), at(DAY, "12:30")),
      ],
      DAY,
    );
    expect(day.timed.map((e) => e.title)).toEqual(["Kept"]);
  });

  it("shows a zero-length event at its time", () => {
    const day = eventsOn([timed("Reminder", at(DAY, "08:00"), at(DAY, "08:00"))], DAY);
    expect(day.timed.map((e) => e.label)).toEqual(["08:00"]);
  });

  it("writes times on the 24-hour clock", () => {
    expect(clock(new Date(`${DAY}T07:05:00`).getTime())).toBe("07:05");
    expect(clock(new Date(`${DAY}T19:30:00`).getTime())).toBe("19:30");
  });
});

describe("in the device's own days", () => {
  const zone = process.env.TZ;
  beforeAll(() => {
    process.env.TZ = "Asia/Kolkata";
  });
  afterAll(() => {
    process.env.TZ = zone;
  });

  it("places a UTC time on the device's local day", () => {
    expect(new Date("2026-12-23T00:00:00Z").getTimezoneOffset()).toBe(-330); // the zone took
    // 19:00 UTC on the 23rd is 00:30 on the 24th in Kolkata
    const rows = [timed("Call", "2026-12-23T19:00:00Z", "2026-12-23T19:30:00Z")];
    expect(eventsOn(rows, DAY).timed).toEqual([]);
    expect(eventsOn(rows, "2026-12-24").timed.map((e) => e.label)).toEqual(["00:30–01:00"]);
  });
});

describe("offline", () => {
  beforeEach(async () => {
    const db = getDB();
    await db.open();
    await db.calendar_events.clear();
  });

  it("reads what the device last pulled", async () => {
    await getDB().calendar_events.put(timed("Standup", at(DAY, "09:30"), at(DAY, "09:45")));
    expect(eventsOn(await calendarRows(), DAY).timed.map((e) => e.title)).toEqual(["Standup"]);
  });
});
