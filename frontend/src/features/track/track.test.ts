import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { getDB } from "../../lib/db";
import type { Metric } from "../../lib/types";
import { addArea, addMetric, addStarterCheckIn, addTracker, loadStructure, move, newMetricVersion } from "./data";
import { configFrom, draftFrom } from "./metricDraft";
import { cadenceLabel, checkCadence, checkMetric, metricSummary } from "./rules";

beforeEach(async () => {
  const db = getDB();
  await db.open();
  await Promise.all(db.tables.map((table) => table.clear()));
});

// ---------------------------------------------------------------- rules (mirror the backend's)

describe("cadence (D-025)", () => {
  it.each([
    ["daily", null],
    ["weekly", [3]],
    ["days", [1, 3, 5]],
    ["whenever", null],
  ] as const)("accepts %s %o", (cadence, days) => {
    expect(checkCadence(cadence, days)).toEqual({ ok: true });
  });

  it.each([
    ["weekly", null, "A weekly tracker needs exactly one day."],
    ["weekly", [1, 2], "A weekly tracker needs exactly one day."],
    ["days", [], "Pick at least one day."],
    ["daily", [1], "A daily tracker doesn’t take days."],
    ["days", [0, 8], "Days are ISO weekdays: 1 (Monday) to 7 (Sunday)."],
  ] as const)("refuses %s %o", (cadence, days, reason) => {
    expect(checkCadence(cadence, days)).toEqual({ ok: false, reason });
  });

  it.each([
    ["daily", null, "Daily"],
    ["weekly", [7], "Weekly · Sun"],
    ["days", [5, 1, 3], "Mon, Wed, Fri"],
    ["days", [1, 2, 3, 4, 5, 6, 7], "Every day"],
    ["whenever", null, "Whenever"],
  ] as const)("labels %s %o as %s", (cadence, days, label) => {
    expect(cadenceLabel(cadence, days)).toBe(label);
  });
});

describe("metric settings (D-027, D-040)", () => {
  it.each([
    { type: "number", unit: "h", options: { step: 0.5 }, target: { value: 7.5, per: "day" } },
    { type: "duration", options: { quick_minutes: [15, 30, 45] } },
    { type: "scale", options: { labels: { "1": "drained", "5": "great" } } },
    { type: "choice", options: { choices: ["rice", "roti", "none"] } },
    { type: "boolean" },
    { type: "text" },
  ] as const)("accepts %o", (config) => {
    expect(checkMetric(config as never)).toEqual({ ok: true });
  });

  it.each([
    { type: "choice", options: null },
    { type: "choice", options: { choices: ["only one"] } },
    { type: "choice", options: { choices: ["a", "b", "c", "d", "e", "f", "g"] } },
    { type: "choice", options: { choices: ["Rice", "rice"] } },
    { type: "scale", target: { value: 4, per: "day" } },
    { type: "text", unit: "words" },
    { type: "duration", unit: "min" },
    { type: "number", options: { step: -1 } },
    { type: "number", target: { value: 0, per: "day" } },
  ] as const)("refuses %o", (config) => {
    expect(checkMetric(config as never).ok).toBe(false);
  });

  it.each([
    [{ type: "number", unit: "h", options: null, target: { value: 7.5, per: "day" } }, "Number · h · aim 7½"],
    [{ type: "scale", unit: null, options: null, target: null }, "1–5"],
    [{ type: "choice", unit: null, options: { choices: ["a", "b", "c"] }, target: null }, "Choice · 3 options"],
    [{ type: "duration", unit: null, options: null, target: { value: 1200, per: "day" } }, "Duration · aim 20"],
    [{ type: "text", unit: null, options: null, target: null }, "Text"],
    [{ type: "number", unit: "pages", options: null, target: { value: 100, per: "week" } }, "Number · pages · aim 100 a week"],
  ] as const)("summarises as SCREENS §7.2 does: %s", (metric, summary) => {
    expect(metricSummary(metric as never)).toBe(summary);
  });
});

describe("the metric editor's form", () => {
  it("stores duration targets in seconds and quick amounts in minutes", () => {
    const draft = { ...draftFrom(null), type: "duration" as const, quickMinutes: "10, 20  40", targetValue: "20" };
    expect(configFrom(draft)).toEqual({
      type: "duration",
      unit: null,
      options: { quick_minutes: [10, 20, 40] },
      target: { value: 1200, per: "day", direction: "at_least" },
    });
  });

  it("trims choices and drops empty ones; reads a stored metric back", () => {
    const draft = { ...draftFrom(null), type: "choice" as const, choices: [" rice ", "roti", " "] };
    expect(configFrom(draft).options).toEqual({ choices: ["rice", "roti"] });

    const stored = { type: "duration", unit: null, options: { quick_minutes: [15, 30] }, target: { value: 1800, per: "week" } };
    expect(draftFrom(stored as unknown as Metric)).toMatchObject({ quickMinutes: "15, 30", targetValue: "30", targetPer: "week" });
  });
});

// ---------------------------------------------------------------- data on the device

describe("building on the device", () => {
  it("the starter check-in is one area, one daily tracker and three metrics, all queued to sync", async () => {
    await addStarterCheckIn([]);

    const { areas } = await loadStructure();
    expect(areas.map((a) => a.name)).toEqual(["Health"]);
    const [tracker] = areas[0]!.trackers;
    expect(tracker).toMatchObject({ name: "Check-in", cadence: "daily", cadence_days: null });
    expect(tracker!.metrics.map((m) => [m.name, m.type])).toEqual([
      ["Energy", "scale"],
      ["Mood", "scale"],
      ["One line", "text"],
    ]);
    expect(await getDB().outbox.count()).toBe(5);
  });

  it("the starter reuses an existing Health area", async () => {
    const health = await addArea("health", []);
    await addStarterCheckIn([health]);

    expect((await loadStructure()).areas).toHaveLength(1);
  });

  it("changing a metric's type is a new version that supersedes the old one", async () => {
    const area = await addArea("Health", []);
    const tracker = await addTracker(area.id, { name: "Sleep", cadence: "daily", cadence_days: null }, []);
    const old = (await addMetric(tracker.id, "Hours", { type: "number", unit: "h" }, [])) as unknown as Metric;

    await newMetricVersion(old, "Sleep length", { type: "duration" });

    const { areas, archived } = await loadStructure();
    const [current] = areas[0]!.trackers[0]!.metrics;
    expect(current).toMatchObject({ name: "Sleep length", type: "duration", version: 2, supersedes: old.id });
    expect((await getDB().metrics.get(old.id))!.archived_at).not.toBeNull();
    // The superseded version is history, not something to restore.
    expect(archived.metrics).toEqual([]);
  });

  it("reorders siblings", async () => {
    const a = await addArea("A", []);
    const b = await addArea("B", [a]);
    const c = await addArea("C", [a, b]);

    await move("areas", [a, b, c], c.id, -1);

    expect((await loadStructure()).areas.map((x) => x.name)).toEqual(["A", "C", "B"]);
  });

  it("weekly and chosen-days trackers keep their days sorted; daily ones keep none", async () => {
    const area = await addArea("Music", []);
    await addTracker(area.id, { name: "Lesson", cadence: "days", cadence_days: [5, 1, 3, 1] }, []);
    await addTracker(area.id, { name: "Guitar", cadence: "daily", cadence_days: [2] }, []);

    const trackers = (await loadStructure()).areas[0]!.trackers;
    expect(trackers.map((t) => t.cadence_days)).toEqual([[1, 3, 5], null]);
  });
});
