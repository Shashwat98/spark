/**
 * The tracking structure on the device: a live view of areas → trackers → metrics, and
 * the builder's actions. Every write goes through the repository (row + outbox in one
 * transaction), so the builder works fully offline and syncs later.
 */

import { useLiveQuery } from "dexie-react-hooks";

import { getDB, type SyncRow } from "../../lib/db";
import { create, update } from "../../lib/repo";
import type { Area, Cadence, Metric, Tracker } from "../../lib/types";
import { type MetricConfig, STARTER_CHECK_IN } from "./rules";

export interface TrackerNode extends Tracker {
  metrics: Metric[];
}
export interface AreaNode extends Area {
  trackers: TrackerNode[];
}
export interface Structure {
  areas: AreaNode[];
  archived: { areas: Area[]; trackers: Tracker[]; metrics: Metric[] };
}

export const bySortOrder = <T extends { sort_order: number | null; created_at: string }>(a: T, b: T) =>
  (a.sort_order ?? Number.MAX_SAFE_INTEGER) - (b.sort_order ?? Number.MAX_SAFE_INTEGER) ||
  a.created_at.localeCompare(b.created_at);

const live = (row: SyncRow) => !row.deleted_at;

export async function loadStructure(): Promise<Structure> {
  const db = getDB();
  const [areas, trackers, metrics] = await Promise.all([
    db.areas.filter(live).toArray() as unknown as Promise<Area[]>,
    db.trackers.filter(live).toArray() as unknown as Promise<Tracker[]>,
    db.metrics.filter(live).toArray() as unknown as Promise<Metric[]>,
  ]);
  const active = <T extends { archived_at: string | null }>(row: T) => !row.archived_at;
  return {
    areas: areas
      .filter(active)
      .sort(bySortOrder)
      .map((area) => ({
        ...area,
        trackers: trackers
          .filter((t) => t.area_id === area.id && active(t))
          .sort(bySortOrder)
          .map((tracker) => ({
            ...tracker,
            metrics: metrics.filter((m) => m.tracker_id === tracker.id && active(m)).sort(bySortOrder),
          })),
      })),
    archived: {
      areas: areas.filter((a) => !active(a)).sort(bySortOrder),
      trackers: trackers.filter((t) => !active(t)).sort(bySortOrder),
      // Superseded versions are history, not something to restore.
      metrics: metrics.filter((m) => !active(m) && !metrics.some((n) => n.supersedes === m.id)),
    },
  };
}

/** The structure, live: re-renders whenever any of it changes on the device. */
export function useStructure(): Structure | undefined {
  return useLiveQuery(loadStructure);
}

const nextOrder = (siblings: { sort_order: number | null }[]) =>
  siblings.reduce((max, s) => Math.max(max, s.sort_order ?? 0), 0) + 1;

const now = () => new Date().toISOString();

// ---------------------------------------------------------------- areas

export async function addArea(name: string, siblings: Area[]): Promise<Area> {
  return (await create("areas", { name: name.trim(), gamified: true, sort_order: nextOrder(siblings) })) as unknown as Area;
}

export const updateArea = (id: string, patch: Partial<Pick<Area, "name" | "gamified">>) =>
  update("areas", id, patch);
export const archiveArea = (id: string) => update("areas", id, { archived_at: now() });
export const unarchiveArea = (id: string) => update("areas", id, { archived_at: null });

// ---------------------------------------------------------------- trackers

export async function addTracker(
  areaId: string,
  fields: { name: string; cadence: Cadence; cadence_days: number[] | null },
  siblings: Tracker[],
): Promise<Tracker> {
  return (await create("trackers", {
    area_id: areaId,
    name: fields.name.trim(),
    description: null,
    cadence: fields.cadence,
    cadence_days: normaliseDays(fields.cadence, fields.cadence_days),
    sort_order: nextOrder(siblings),
  })) as unknown as Tracker;
}

export function normaliseDays(cadence: Cadence, days: number[] | null): number[] | null {
  return cadence === "daily" || cadence === "whenever" ? null : [...new Set(days ?? [])].sort();
}

export const updateTracker = (id: string, patch: Record<string, unknown>) => update("trackers", id, patch);
export const archiveTracker = (id: string) => update("trackers", id, { archived_at: now() });
export const unarchiveTracker = (id: string) => update("trackers", id, { archived_at: null });

// ---------------------------------------------------------------- metrics

export async function addMetric(trackerId: string, name: string, config: MetricConfig, siblings: Metric[]) {
  return create("metrics", {
    tracker_id: trackerId,
    name: name.trim(),
    type: config.type,
    unit: config.unit || null,
    options: config.options ?? null,
    target: config.target ?? null,
    version: 1,
    supersedes: null,
    sort_order: nextOrder(siblings),
  });
}

export const updateMetric = (id: string, patch: Record<string, unknown>) => update("metrics", id, patch);
export const archiveMetric = (id: string) => update("metrics", id, { archived_at: now() });
export const unarchiveMetric = (id: string) => update("metrics", id, { archived_at: null });

/**
 * Change a metric's type the only way allowed: a new version that supersedes it, with the
 * old one archived, in one transaction (DATA_MODEL; D-005). Its logs keep their meaning.
 */
export async function newMetricVersion(old: Metric, name: string, config: MetricConfig): Promise<void> {
  const db = getDB();
  await db.transaction("rw", [db.metrics, db.outbox, db.meta], async () => {
    await create("metrics", {
      tracker_id: old.tracker_id,
      name: name.trim(),
      type: config.type,
      unit: config.unit || null,
      options: config.options ?? null,
      target: config.target ?? null,
      version: old.version + 1,
      supersedes: old.id,
      sort_order: old.sort_order,
    });
    await update("metrics", old.id, { archived_at: now() });
  });
}

// ---------------------------------------------------------------- reordering

/** Move one item up or down among its siblings, renumbering sort_order as needed. */
export async function move(
  table: "areas" | "trackers" | "metrics",
  siblings: { id: string; sort_order: number | null }[],
  id: string,
  direction: -1 | 1,
): Promise<void> {
  const index = siblings.findIndex((s) => s.id === id);
  const target = index + direction;
  if (index < 0 || target < 0 || target >= siblings.length) return;
  const order = siblings.map((s) => s.id);
  [order[index], order[target]] = [order[target]!, order[index]!];
  const db = getDB();
  await db.transaction("rw", [db.table_(table), db.outbox, db.meta], async () => {
    for (const [position, rowId] of order.entries()) {
      const current = siblings.find((s) => s.id === rowId)!;
      if (current.sort_order !== position + 1) await update(table, rowId, { sort_order: position + 1 });
    }
  });
}

// ---------------------------------------------------------------- the starter check-in

export async function addStarterCheckIn(existingAreas: Area[]): Promise<void> {
  const db = getDB();
  await db.transaction("rw", [db.areas, db.trackers, db.metrics, db.outbox, db.meta], async () => {
    const reuse = existingAreas.find((a) => a.name.toLowerCase() === STARTER_CHECK_IN.area.name.toLowerCase());
    const area = reuse ?? (await addArea(STARTER_CHECK_IN.area.name, existingAreas));
    const tracker = await addTracker(area.id, STARTER_CHECK_IN.tracker, []);
    for (const [i, metric] of STARTER_CHECK_IN.metrics.entries()) {
      await create("metrics", {
        tracker_id: tracker.id,
        name: metric.name,
        type: metric.type,
        unit: null,
        options: metric.options,
        target: null,
        version: 1,
        supersedes: null,
        sort_order: i + 1,
      });
    }
  });
}
