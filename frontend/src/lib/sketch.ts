/**
 * Spark's tracker sketch (P2-22, SCREENS §7.1–7.2, D-088), on the device.
 *
 * - **Sketch it** queues an interactive job on the laptop (`POST /api/trackers/propose`) and
 *   remembers it here, so you can leave: Track picks the sketch up when it's ready.
 * - **The sketch** is kept on this device (`localStorage`), edited in place, and nothing is
 *   saved to your trackers until **Keep**. Keep creates the areas, trackers and metrics in
 *   one transaction through the repository (offline-safe, client ids); Undo tombstones them.
 */

import { useSyncExternalStore } from "react";

import type { components } from "./api-types";
import { type SparkDB, type SyncRow, getDB } from "./db";
import { apiJson, jsonBody } from "./http";
import { create, remove, update } from "./repo";

type Api = components["schemas"];
export type SketchJob = Api["SketchJobOut"];

export interface SketchMetric {
  key: string;
  name: string;
  type: "number" | "duration" | "scale" | "boolean" | "choice" | "text";
  unit: string | null;
  options: Record<string, unknown> | null;
  target: Record<string, unknown> | null;
}

export interface SketchTracker {
  key: string;
  name: string;
  cadence: "daily" | "weekly" | "days" | "whenever";
  cadence_days: number[] | null;
  metrics: SketchMetric[];
  /** Changed by you: no longer just Spark's (it turns solid). */
  edited: boolean;
}

export interface SketchArea {
  key: string;
  name: string;
  /** An existing area of the same name, reused on Keep. */
  area_id: string | null;
  gamified: boolean;
  trackers: SketchTracker[];
}

export interface SketchState {
  text: string;
  /** The job being written on the laptop. */
  jobId: string | null;
  areas: SketchArea[] | null;
  problem: string | null;
}

// ---------------------------------------------------------------- the store (this device)

const KEY = "spark.sketch";
const EMPTY: SketchState = { text: "", jobId: null, areas: null, problem: null };
let current: SketchState | null = null;
const listeners = new Set<() => void>();

function read(): SketchState {
  if (current) return current;
  try {
    current = { ...EMPTY, ...(JSON.parse(localStorage.getItem(KEY) ?? "null") as Partial<SketchState> | null) };
  } catch {
    current = EMPTY;
  }
  return current;
}

export function getSketch(): SketchState {
  return read();
}

export function setSketch(patch: Partial<SketchState>): void {
  current = { ...read(), ...patch };
  try {
    localStorage.setItem(KEY, JSON.stringify(current));
  } catch {
    // kept for this visit only
  }
  for (const listener of listeners) listener();
}

export function useSketch(): SketchState {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    read,
    read,
  );
}

/** Forget the sketch (Start over keeps what you wrote). */
export function startOver(keepText = true): void {
  setSketch({ ...EMPTY, text: keepText ? read().text : "" });
}

// ---------------------------------------------------------------- asking the laptop

export function requestSketch(text: string): Promise<SketchJob> {
  return apiJson<SketchJob>("/api/trackers/propose", jsonBody({ text }));
}

export function readSketch(jobId: string): Promise<SketchJob> {
  return apiJson<SketchJob>(`/api/trackers/propose/${jobId}`);
}

let counter = 0;
export const newKey = () => `k${Date.now().toString(36)}${(counter++).toString(36)}`;

/** The laptop's sketch as an editable one. Existing areas keep their levels setting. */
export function fromApi(sketch: Api["Sketch"], existing: SyncRow[] = []): SketchArea[] {
  return sketch.areas.map((a) => {
    const area = existing.find((e) => e.id === a.area_id && !e.deleted_at && !e.archived_at);
    return {
      key: newKey(),
      name: area ? String(area.name) : a.name,
      area_id: area ? area.id : null,
      gamified: area ? area.gamified !== false : true,
      trackers: a.trackers.map((t) => ({
        key: newKey(),
        name: t.name,
        cadence: t.cadence,
        cadence_days: t.cadence_days ?? null,
        edited: false,
        metrics: t.metrics.map((m) => ({
          key: newKey(),
          name: m.name,
          type: m.type,
          unit: m.unit ?? null,
          options: (m.options as Record<string, unknown> | null | undefined) ?? null,
          target: (m.target as Record<string, unknown> | null | undefined) ?? null,
        })),
      })),
    };
  });
}

export function trackerCount(areas: SketchArea[] | null): number {
  return (areas ?? []).reduce((n, a) => n + a.trackers.length, 0);
}

/** "Keep these 3 trackers". */
export function keepLabel(count: number): string {
  return `Keep ${count === 1 ? "this tracker" : `these ${count} trackers`}`;
}

// ---------------------------------------------------------------- editing

type Areas = SketchArea[];

export function editArea(areas: Areas, key: string, patch: Partial<Pick<SketchArea, "name" | "gamified">>): Areas {
  return areas.map((a) => (a.key === key ? { ...a, ...patch } : a));
}

export function removeArea(areas: Areas, key: string): Areas {
  return areas.filter((a) => a.key !== key);
}

export function addArea(areas: Areas, name: string, gamified: boolean): Areas {
  return [...areas, { key: newKey(), name: name.trim(), area_id: null, gamified, trackers: [] }];
}

const mapTracker = (areas: Areas, key: string, fn: (t: SketchTracker) => SketchTracker | null): Areas =>
  areas.map((a) => ({
    ...a,
    trackers: a.trackers.flatMap((t) => {
      if (t.key !== key) return [t];
      const next = fn(t);
      return next ? [next] : [];
    }),
  }));

export function editTracker(
  areas: Areas,
  key: string,
  patch: Partial<Pick<SketchTracker, "name" | "cadence" | "cadence_days">>,
): Areas {
  return mapTracker(areas, key, (t) => ({ ...t, ...patch, edited: true }));
}

export function removeTracker(areas: Areas, key: string): Areas {
  return mapTracker(areas, key, () => null);
}

export function addTracker(
  areas: Areas,
  areaKey: string,
  fields: Pick<SketchTracker, "name" | "cadence" | "cadence_days">,
): Areas {
  return areas.map((a) =>
    a.key === areaKey
      ? { ...a, trackers: [...a.trackers, { key: newKey(), ...fields, name: fields.name.trim(), metrics: [], edited: true }] }
      : a,
  );
}

export type MetricFields = Omit<SketchMetric, "key">;

export function setMetric(areas: Areas, trackerKey: string, metricKey: string | null, fields: MetricFields | null): Areas {
  return mapTracker(areas, trackerKey, (t) => {
    let metrics = t.metrics;
    if (metricKey === null) {
      if (fields) metrics = [...metrics, { key: newKey(), ...fields }];
    } else if (fields === null) {
      metrics = metrics.filter((m) => m.key !== metricKey);
    } else {
      metrics = metrics.map((m) => (m.key === metricKey ? { ...m, ...fields } : m));
    }
    return { ...t, metrics, edited: true };
  });
}

/** Trackers with no metric can't be kept (a tracker logs something). */
export function emptyTrackers(areas: Areas): SketchTracker[] {
  return areas.flatMap((a) => a.trackers.filter((t) => t.metrics.length === 0));
}

// ---------------------------------------------------------------- keeping

export interface Kept {
  rows: { table: "areas" | "trackers" | "metrics"; id: string }[];
  levels: { id: string; gamified: boolean }[];
}

/** Create everything in one transaction; returns what Undo needs. */
export async function keepSketch(areas: Areas, db: SparkDB = getDB()): Promise<Kept> {
  const kept: Kept = { rows: [], levels: [] };
  await db.transaction("rw", [db.areas, db.trackers, db.metrics, db.outbox, db.meta], async () => {
    const live = (await db.areas.toArray()).filter((a) => !a.deleted_at && !a.archived_at);
    let areaOrder = live.reduce((max, a) => Math.max(max, Number(a.sort_order ?? 0)), 0);
    for (const area of areas) {
      if (area.trackers.length === 0) continue;
      const existing = area.area_id ? live.find((a) => a.id === area.area_id) : undefined;
      let areaId: string;
      if (existing) {
        areaId = existing.id;
        if ((existing.gamified !== false) !== area.gamified) {
          kept.levels.push({ id: existing.id, gamified: existing.gamified !== false });
          await update("areas", existing.id, { gamified: area.gamified }, db);
        }
      } else {
        const row = await create("areas", { name: area.name.trim(), gamified: area.gamified, sort_order: ++areaOrder }, db);
        areaId = row.id;
        kept.rows.push({ table: "areas", id: row.id });
      }
      const siblings = (await db.trackers.toArray()).filter((t) => t.area_id === areaId && !t.deleted_at);
      let trackerOrder = siblings.reduce((max, t) => Math.max(max, Number(t.sort_order ?? 0)), 0);
      for (const tracker of area.trackers) {
        const row = await create(
          "trackers",
          {
            area_id: areaId,
            name: tracker.name.trim(),
            description: null,
            cadence: tracker.cadence,
            cadence_days: tracker.cadence === "daily" || tracker.cadence === "whenever" ? null : [...new Set(tracker.cadence_days ?? [])].sort(),
            sort_order: ++trackerOrder,
          },
          db,
        );
        kept.rows.push({ table: "trackers", id: row.id });
        for (const [i, metric] of tracker.metrics.entries()) {
          const m = await create(
            "metrics",
            {
              tracker_id: row.id,
              name: metric.name.trim(),
              type: metric.type,
              unit: metric.unit,
              options: metric.options,
              target: metric.target,
              version: 1,
              supersedes: null,
              sort_order: i + 1,
            },
            db,
          );
          kept.rows.push({ table: "metrics", id: m.id });
        }
      }
    }
  });
  return kept;
}

/** Undo of Keep: tombstone what was made (children first), and put back levels. */
export async function unkeepSketch(kept: Kept, db: SparkDB = getDB()): Promise<void> {
  await db.transaction("rw", [db.areas, db.trackers, db.metrics, db.outbox, db.meta], async () => {
    for (const row of [...kept.rows].reverse()) await remove(row.table, row.id, db);
    for (const level of kept.levels) await update("areas", level.id, { gamified: level.gamified }, db);
  });
}
