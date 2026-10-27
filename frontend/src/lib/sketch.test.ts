import "fake-indexeddb/auto";

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { components } from "./api-types";
import { type SyncRow, getDB } from "./db";
import * as sk from "./sketch";

const API: components["schemas"]["Sketch"] = {
  areas: [
    {
      name: "Health",
      area_id: "health",
      trackers: [
        {
          name: "Sleep",
          cadence: "daily",
          cadence_days: null,
          metrics: [{ name: "Hours", type: "number", unit: "h", options: null, target: { value: 7.5, per: "day", direction: "at_least" } }],
        },
      ],
    },
    {
      name: "Music",
      area_id: null,
      trackers: [
        {
          name: "Guitar",
          cadence: "days",
          cadence_days: [2, 4, 6],
          metrics: [{ name: "Practice", type: "duration", unit: null, options: null, target: null }],
        },
      ],
    },
  ],
};
const T = "2026-10-27T10:00:00.000Z";
const health = { id: "health", name: "Health", gamified: false, sort_order: 1, archived_at: null, deleted_at: null, created_at: T, updated_at: T, origin_device: "phone", server_seq: 1 } as SyncRow;

describe("the sketch from the laptop", () => {
  it("becomes editable, reusing an existing area and its levels", () => {
    const areas = sk.fromApi(API, [health]);
    expect(areas.map((a) => [a.name, a.area_id, a.gamified])).toEqual([
      ["Health", "health", false],
      ["Music", null, true],
    ]);
    expect(sk.trackerCount(areas)).toBe(2);
    expect(sk.keepLabel(2)).toBe("Keep these 2 trackers");
    expect(sk.keepLabel(1)).toBe("Keep this tracker");
    expect(areas.flatMap((a) => a.trackers.map((t) => t.edited))).toEqual([false, false]);
  });

  it("is edited in place; an edited tracker is yours", () => {
    let areas = sk.fromApi(API);
    const guitar = areas[1]!.trackers[0]!;
    areas = sk.editTracker(areas, guitar.key, { name: "Guitar practice", cadence: "weekly", cadence_days: [6] });
    areas = sk.setMetric(areas, guitar.key, null, { name: "How it went", type: "scale", unit: null, options: null, target: null });
    areas = sk.removeTracker(areas, areas[0]!.trackers[0]!.key);
    areas = sk.addArea(areas, "Career", true);
    areas = sk.addTracker(areas, areas[2]!.key, { name: "Applications", cadence: "whenever", cadence_days: null });
    const edited = areas[1]!.trackers[0]!;
    expect(edited).toMatchObject({ name: "Guitar practice", cadence: "weekly", cadence_days: [6], edited: true });
    expect(edited.metrics.map((m) => m.name)).toEqual(["Practice", "How it went"]);
    expect(sk.trackerCount(areas)).toBe(2);
    expect(sk.emptyTrackers(areas).map((t) => t.name)).toEqual(["Applications"]);
  });
});

describe("keeping it", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.areas.clear(), db.trackers.clear(), db.metrics.clear(), db.outbox.clear()]);
    await db.areas.put(health);
  });

  it("creates real trackers in one go, and Undo takes them back", async () => {
    const db = getDB();
    const areas = sk.editArea(sk.fromApi(API, [health]), sk.fromApi(API, [health])[0]!.key, {});
    areas[0]!.gamified = true; // the Levels switch turned on for an existing area
    const kept = await sk.keepSketch(areas);

    const trackers = await db.trackers.toArray();
    expect(trackers.map((t) => [t.name, t.cadence, t.cadence_days]).sort()).toEqual([
      ["Guitar", "days", [2, 4, 6]],
      ["Sleep", "daily", null],
    ]);
    const music = (await db.areas.toArray()).find((a) => a.name === "Music")!;
    expect(trackers.find((t) => t.name === "Guitar")!.area_id).toBe(music.id);
    expect(trackers.find((t) => t.name === "Sleep")!.area_id).toBe("health"); // reused
    const [hours] = await db.metrics.where("tracker_id").equals(trackers.find((t) => t.name === "Sleep")!.id).toArray();
    expect(hours).toMatchObject({ name: "Hours", type: "number", unit: "h", version: 1, target: { value: 7.5 } });
    expect((await db.areas.get("health"))!.gamified).toBe(true);
    expect(await db.outbox.count()).toBeGreaterThan(0);

    await sk.unkeepSketch(kept);
    expect((await db.trackers.toArray()).every((t) => t.deleted_at)).toBe(true);
    expect((await db.areas.get(music.id))!.deleted_at).not.toBeNull();
    expect((await db.areas.get("health"))!).toMatchObject({ deleted_at: null, gamified: false });
  });
});

describe("on this device", () => {
  beforeEach(() => {
    const store = new Map<string, string>();
    vi.stubGlobal("localStorage", {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
      removeItem: (k: string) => void store.delete(k),
    });
  });
  afterEach(() => vi.unstubAllGlobals());

  it("remembers the job and the sketch; Start over keeps what you wrote", () => {
    sk.setSketch({ text: "Sleep and guitar", jobId: "job-1" });
    expect(JSON.parse(localStorage.getItem("spark.sketch")!)).toMatchObject({ text: "Sleep and guitar", jobId: "job-1" });
    sk.setSketch({ jobId: null, areas: sk.fromApi(API) });
    expect(sk.getSketch().areas).toHaveLength(2);
    sk.startOver();
    expect(sk.getSketch()).toEqual({ text: "Sleep and guitar", jobId: null, areas: null, problem: null });
  });
});
