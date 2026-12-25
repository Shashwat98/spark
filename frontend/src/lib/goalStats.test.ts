import "fake-indexeddb/auto";

import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";

import { type SyncRow, getDB, setMeta } from "./db";
import { GOAL_FREE_WINDOW_KEY, GOAL_WEEK_MINUTES_KEY, freeMinutes, goalFit, planMinutes, statusLine, weekStats } from "./goalStats";
import cases from "./goalStats.cases.json";

// The cases are written in UTC days, as the laptop's test reads them.
const zone = process.env.TZ;
beforeAll(() => {
  process.env.TZ = cases.tz;
});
afterAll(() => {
  process.env.TZ = zone;
});

async function loadWorld() {
  const db = getDB();
  for (const [table, rows] of Object.entries(cases.rows)) {
    await db.table(table).bulkPut(rows as SyncRow[]);
  }
}

beforeEach(async () => {
  const db = getDB();
  await Promise.all(db.tables.map((t) => t.clear()));
  await loadWorld();
});

describe("the shared goal numbers (goalStats.cases.json)", () => {
  it("runs in the cases' time zone", () => {
    expect(new Date("2027-01-04T00:00:00Z").getHours()).toBe(0);
  });

  it.each(cases.week)("week: $name", async (c) => {
    const { items, ...found } = await weekStats(c.goal_id, c.week_start);
    expect(found).toEqual(c.expect);
    // The items (P3-09) are the week per target: their sums are the totals, as in the Python test.
    for (const key of ["planned_minutes", "done_minutes", "things", "things_done"] as const) {
      expect(items.reduce((sum, i) => sum + i[key], 0)).toBe(found[key]);
    }
    expect(items.every((i) => i.things > 0)).toBe(true);
  });

  it.each(cases.fit)("fit: $name", async (c) => {
    await setMeta(getDB(), GOAL_WEEK_MINUTES_KEY, c.week_minutes);
    await setMeta(getDB(), GOAL_FREE_WINDOW_KEY, c.free_window);
    expect(await goalFit(c.goal_id, c.week_start)).toEqual(c.expect);
  });

  it("counts overlapping busy time once in the free window (the twin of the Python test)", async () => {
    const db = getDB();
    await db.calendar_events.clear();
    const event = (n: number, starts_at: string, ends_at: string) => ({
      id: `00000000-0000-0000-0000-00000000000${n}`,
      created_at: "2027-01-01T00:00:00Z",
      updated_at: "2027-01-01T00:00:00Z",
      deleted_at: null,
      origin_device: "laptop",
      server_seq: n,
      calendar_id: "primary",
      event_id: `e${n}`,
      title: "Busy",
      all_day: false,
      starts_at,
      ends_at,
      start_date: null,
      end_date: null,
      busy: true,
      spark_task_id: null,
    });
    await db.calendar_events.bulkPut([
      event(1, "2027-01-04T18:30:00Z", "2027-01-04T19:30:00Z"),
      event(2, "2027-01-04T19:00:00Z", "2027-01-04T20:00:00Z"),
      event(3, "2027-01-04T21:30:00Z", "2027-01-04T23:00:00Z"),
    ]);
    // 5 x 240 = 1200; Monday loses 18:30-20:00 (90) and 21:30-22:00 (30)
    expect(await freeMinutes("2027-01-04", { weekdays: { start: "18:00", end: "22:00" }, weekends: null })).toBe(1080);
  });
});

describe("goal numbers", () => {
  it("count a plan's repeating hours, not its one-offs or limits", () => {
    const target = { value: 1, per: "day" };
    expect(
      planMinutes([
        { kind: "action", est_minutes: 90 },
        { kind: "metric", est_minutes: 60, target },
        { kind: "metric", est_minutes: 30, target: { ...target, direction: "at_most" } },
        { kind: "once", est_minutes: 45 },
      ]),
    ).toBe(150);
  });

  it.each([
    [{ week_number: 2, weeks: 13, things: 5, things_done: 3 }, "Week 2 of 13 · 3 of 5 this week"],
    [{ week_number: 3, weeks: 8, things: 0, things_done: 0 }, "Week 3 of 8"],
    [{ week_number: 15, weeks: 13, things: 2, things_done: 0 }, "Week 15 · 0 of 2 this week"],
    [{ week_number: null, weeks: 13, things: 0, things_done: 0 }, null],
  ])("status line %#", (stats, line) => {
    expect(statusLine(stats)).toBe(line);
  });

  it("read the week total as unasked when the device has never seen it", async () => {
    const fit = await goalFit(cases.fit[0]!.goal_id, cases.fit[0]!.week_start);
    expect(fit.week_minutes).toBeNull();
    expect(fit.all_goals_over_minutes).toBeNull();
  });

  it("refuse something that isn't a goal", async () => {
    await expect(weekStats(cases.rows.tasks[0]!.id, "2027-01-04")).rejects.toThrow("isn't on this device");
  });
});
