import { describe, expect, it } from "vitest";

import { niceStep, yScale } from "../features/history/scale";
import {
  type HistoryRows,
  areaXp,
  buildHistory,
  choiceCounts,
  displayValue,
  minutesText,
  percentile,
  summarise,
  valuesByDay,
  versionChain,
} from "./history";
import type { Area, Event, Metric, Task, Tracker } from "./types";

// 2026-10-22 is a Thursday.
const TODAY = "2026-10-22";
let seq = 0;
const base = () => ({
  id: `id-${++seq}`,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
  deleted_at: null,
  origin_device: "web-test",
  server_seq: 0,
});
const area = (f: Partial<Area> = {}) => ({ ...base(), name: "Health", colour: null, icon: null, gamified: true, sort_order: 1, archived_at: null, ...f }) as Area;
const tracker = (areaId: string, f: Partial<Tracker> = {}) =>
  ({ ...base(), area_id: areaId, name: "Sleep", description: null, cadence: "daily", cadence_days: null, sort_order: 1, archived_at: null, ...f }) as Tracker;
const metric = (trackerId: string, f: Partial<Metric> = {}) =>
  ({ ...base(), tracker_id: trackerId, name: "Hours", type: "number", unit: "h", options: null, target: null, version: 1, supersedes: null, sort_order: 1, archived_at: null, ...f }) as Metric;
const log = (metricId: string, day: string, num: number | null, text: string | null = null, hour = 8) =>
  ({
    ...base(),
    ts: new Date(`${day}T${String(hour).padStart(2, "0")}:00:00`).toISOString(),
    kind: "metric_log",
    metric_id: metricId,
    task_id: null,
    node_id: null,
    value_num: num,
    value_text: text,
    payload: {},
  }) as Event;
const day = (n: number) => `2026-10-${String(n).padStart(2, "0")}`;
const v = (num: number | null, text: string | null = null) => ({ day: TODAY, num, text });

describe("one value per day, across versions (D-005)", () => {
  it("takes each day's latest log and skips tombstones and proposals", () => {
    const m = "m";
    const events = [
      log(m, day(20), 6, null, 7),
      log(m, day(20), 7, null, 21),
      { ...log(m, day(21), 9), deleted_at: "2026-10-21T10:00:00Z" },
      { ...log(m, day(19), 5), payload: { status: "proposed" } },
    ] as Event[];
    expect([...valuesByDay(events, [m]).values()].map((x) => [x.day, x.num])).toEqual([[day(20), 7]]);
  });

  it("follows supersedes back through versions of the same type only", () => {
    const t = "t";
    const v1 = metric(t, { type: "scale" });
    const v2 = metric(t, { type: "number", supersedes: v1.id, version: 2 });
    const v3 = metric(t, { type: "number", supersedes: v2.id, version: 3 });
    expect(versionChain(v3, [v1, v2, v3])).toEqual([v3.id, v2.id]);
  });
});

describe("words (SCREENS §8.2): describe, never judge", () => {
  it("numbers: the middle half of the days, at the metric's grain", () => {
    const nights = [6, 6.5, 7, 7, 7.5, 8, 8, 8.5].map((n) => v(n)); // 25th pct 6.875, 75th 8
    expect(summarise({ type: "number", unit: "h", options: { step: 0.5 } }, nights, 30)).toBe("Most days fall between 7 and 8 h.");
    expect(summarise({ type: "number", unit: "km", options: null }, [v(5), v(5)], 30)).toBe("Most days are around 5 km.");
  });

  it("durations in minutes, scales out of 5, yes/no as a count", () => {
    expect(summarise({ type: "duration", unit: null, options: null }, [v(1800), v(1800), v(2700)], 30)).toBe(
      "Most days fall between 30 and 38 minutes.",
    );
    expect(summarise({ type: "scale", unit: null, options: null }, [v(3), v(4), v(4), v(4)], 30)).toBe("Mostly 4 out of 5.");
    expect(summarise({ type: "boolean", unit: null, options: null }, [v(1), v(0), v(1)], 30)).toBe("Yes on 2 of 3 logged days.");
  });

  it("choices: the most common answer, or a tie", () => {
    const meals = [v(null, "Home"), v(null, "Home"), v(null, "Out")];
    expect(summarise({ type: "choice", unit: null, options: null }, meals, 30)).toBe("Most often Home: 2 of 3 days.");
    expect(summarise({ type: "choice", unit: null, options: null }, [v(null, "A"), v(null, "B")], 30)).toBe("A and B, about equally.");
    expect(choiceCounts([v(null, "Out")], ["Home", "Out"])).toEqual([
      { choice: "Out", count: 1 },
      { choice: "Home", count: 0 },
    ]);
  });

  it("nothing logged is said plainly", () => {
    expect(summarise({ type: "number", unit: "h", options: null }, [], 90)).toBe("Nothing logged in the last 90 days.");
  });

  it("never uses judging words", () => {
    const all = [
      summarise({ type: "number", unit: "h", options: null }, [v(1), v(9)], 30),
      summarise({ type: "boolean", unit: null, options: null }, [v(0), v(0)], 30),
    ].join(" ");
    expect(all).not.toMatch(/better|worse|below|above|target|missed|only/i);
  });

  it("values read like the readouts", () => {
    expect(displayValue({ type: "number", unit: "h" }, v(7.5))).toBe("7½ h");
    expect(displayValue({ type: "duration", unit: null }, v(4500))).toBe("1 h 15 min");
    expect(displayValue({ type: "scale", unit: null }, v(3))).toBe("3 of 5");
    expect(displayValue({ type: "boolean", unit: null }, v(0))).toBe("Not today");
    expect(minutesText(45)).toBe("45 min");
    expect(percentile([1, 2, 3, 4], 0.5)).toBe(2.5);
  });
});

describe("the whole view", () => {
  const health = area();
  const sleep = tracker(health.id);
  const hours = metric(sleep.id);
  const quality = metric(sleep.id, { name: "Quality", type: "scale", unit: null, sort_order: 2 });
  // Logged 1–12 Oct (a run of 12), then 16–22 Oct except 19.
  const logged = [...Array.from({ length: 12 }, (_, i) => i + 1), 16, 17, 18, 20, 21, 22];
  const rows: HistoryRows = {
    areas: [health],
    trackers: [sleep],
    metrics: [hours, quality],
    events: [...logged.map((d) => log(hours.id, day(d), 7)), log(quality.id, day(22), 4)],
    tasks: [],
  };

  it("caption: the last 7 days and the best run, counted, never reset", () => {
    const h = buildHistory(rows, hours.id, 30, TODAY)!;
    expect(h.caption).toBe("6 of the last 7 days logged · best run 12");
    expect(h.logged).toBe(18);
    expect(h.days).toHaveLength(30);
    expect(h.days.at(-1)).toMatchObject({ day: TODAY, num: 7, logged: true });
    expect(h.days.find((d) => d.day === day(19))).toMatchObject({ logged: false, num: null });
  });

  it("siblings and their values feed the tooltip and table", () => {
    const h = buildHistory(rows, hours.id, 30, TODAY)!;
    expect(h.siblings.map((s) => s.name)).toEqual(["Quality"]);
    expect(h.siblingValues.get(quality.id)?.get(TODAY)).toBe("4 of 5");
  });

  it("the level, or null when levels are off", () => {
    expect(buildHistory(rows, hours.id, 30, TODAY)!.level).toBe(1); // 19 logs = 190 XP
    const off = { ...rows, areas: [{ ...health, gamified: false }] };
    expect(buildHistory(off, hours.id, 30, TODAY)!.level).toBeNull();
  });

  it("XP: +10 per log, +20 per task done in the area", () => {
    const task = { ...base(), title: "Stretch", area_id: health.id } as unknown as Task;
    const done = { ...log("x", day(22), null), kind: "task_done", metric_id: null, task_id: task.id } as Event;
    expect(areaXp({ ...rows, tasks: [task], events: [...rows.events, done] }, health.id)).toBe(19 * 10 + 20);
  });

  it("a missing or deleted metric is null", () => {
    expect(buildHistory(rows, "nope", 30, TODAY)).toBeNull();
  });
});

describe("chart scale", () => {
  it("nice steps", () => {
    expect([0.3, 1.4, 2.2, 4, 7].map(niceStep)).toEqual([0.5, 2, 2.5, 5, 10]);
  });

  it("three gridlines at round values that hold the data", () => {
    const { lo, hi, ticks } = yScale([6, 8.5]);
    expect(lo).toBeLessThanOrEqual(6);
    expect(hi).toBeGreaterThanOrEqual(8.5);
    expect(ticks).toHaveLength(3);
    expect(yScale([6, 8.5]).ticks).toEqual([6, 7.5, 9]);
    expect(yScale([15, 60]).ticks).toEqual([0, 30, 60]);
    expect(yScale([7, 7]).ticks).toHaveLength(3);
    expect(yScale([], { min: 1, max: 5 }).ticks).toEqual([1, 3, 5]);
  });
});
