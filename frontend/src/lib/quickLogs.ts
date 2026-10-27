/**
 * Proposed logs from quick logs (P2-21, D-087), read and decided on the device.
 *
 * The laptop reads a synced quick log into at most three proposed `metric_log` events
 * (`payload.status = 'proposed'`, `payload.source_quick_log`). They sync here and show as
 * suggestion cards on Today ("Guitar · 30 min?"). **Confirm** sets the status to
 * `confirmed`: it's a log from then on, counted like any other (it already has the quick
 * log's time). **Not quite** tombstones it. Both work offline and offer Undo. Nothing is
 * applied on its own.
 */

import type { SparkDB, SyncRow } from "./db";
import { getDB } from "./db";
import { displayValue } from "./history";
import { remove, restore, update } from "./repo";
import { showToast } from "./toast";

export interface ProposedLog {
  event: SyncRow;
  metric: SyncRow;
  tracker: SyncRow;
  /** The quick log it came from, when it's on this device. */
  quickLog: SyncRow | undefined;
  /** "Guitar · 30 min?" */
  label: string;
}

const live = (row: SyncRow | undefined): row is SyncRow => Boolean(row) && !row!.deleted_at;
const payload = (row: SyncRow) => (row.payload ?? {}) as Record<string, unknown>;

export function isProposed(event: SyncRow): boolean {
  return event.kind === "metric_log" && live(event) && payload(event).status === "proposed";
}

/** "Guitar · 30 min?", with the metric's name too when the tracker has several. */
export function proposalLabel(event: SyncRow, metric: SyncRow, tracker: SyncRow, metricsInTracker: number): string {
  const value = displayValue(
    { type: metric.type as never, unit: (metric.unit as string | null) ?? null },
    { num: (event.value_num as number | null) ?? null, text: (event.value_text as string | null) ?? null },
  );
  const name = metricsInTracker > 1 && metric.name !== tracker.name ? `${tracker.name} · ${metric.name}` : String(tracker.name);
  return `${name} · ${value}?`;
}

/** Proposed logs on the device, newest first, with what they need to be shown. */
export function proposedLogs(events: SyncRow[], metrics: SyncRow[], trackers: SyncRow[]): ProposedLog[] {
  const metricById = new Map(metrics.map((m) => [m.id, m]));
  const trackerById = new Map(trackers.map((t) => [t.id, t]));
  const eventById = new Map(events.map((e) => [e.id, e]));
  const perTracker = new Map<string, number>();
  for (const m of metrics) {
    if (live(m) && !m.archived_at) perTracker.set(String(m.tracker_id), (perTracker.get(String(m.tracker_id)) ?? 0) + 1);
  }
  const out: ProposedLog[] = [];
  for (const event of events) {
    if (!isProposed(event)) continue;
    const metric = metricById.get(String(event.metric_id));
    const tracker = metric && trackerById.get(String(metric.tracker_id));
    if (!live(metric) || !live(tracker)) continue;
    const quickLog = eventById.get(String(payload(event).source_quick_log));
    out.push({
      event,
      metric,
      tracker,
      quickLog: live(quickLog) ? quickLog : undefined,
      label: proposalLabel(event, metric, tracker, perTracker.get(tracker.id) ?? 1),
    });
  }
  return out.sort((a, b) => Date.parse(String(b.event.ts)) - Date.parse(String(a.event.ts)) || a.event.id.localeCompare(b.event.id));
}

const withStatus = (event: SyncRow, status: "proposed" | "confirmed") => ({ payload: { ...payload(event), status } });

/** Confirm: it's a log now. Toast "Logged · Undo". */
export async function confirmLog(p: ProposedLog, db: SparkDB = getDB()): Promise<void> {
  await update("events", p.event.id, withStatus(p.event, "confirmed"), db);
  showToast("Logged", () => void update("events", p.event.id, withStatus(p.event, "proposed"), db));
}

/** Not quite: the proposal goes. Toast "Dropped · Undo". */
export async function dismissLog(p: ProposedLog, db: SparkDB = getDB()): Promise<void> {
  await remove("events", p.event.id, db);
  showToast("Dropped", () => void restore("events", p.event.id, db));
}
