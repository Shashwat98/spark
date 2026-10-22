/**
 * The on-device store (ARCHITECTURE.md §4): Dexie mirrors of the synced tables, the outbox
 * of local writes waiting to sync, a few keys in `meta` (the pull cursor, this device's
 * id), and changes the laptop refused, kept aside for the "needs a look" state (D-036).
 *
 * Only the repository layer (repo.ts) and the sync engine (sync.ts) write here.
 */

import { Dexie, type Table } from "dexie";

/** The tables the phone can write and that sync in Phase 1 (D-045). */
export const SYNC_TABLES = ["areas", "trackers", "metrics", "nodes", "tasks", "events"] as const;
export type SyncTable = (typeof SYNC_TABLES)[number];

/** A synced row as stored on the device: the server's columns, with times as ISO strings. */
export interface SyncRow {
  id: string;
  created_at: string;
  updated_at: string;
  deleted_at: string | null;
  origin_device: string;
  /** Set once the row has come back from the laptop. */
  server_seq?: number;
  [column: string]: unknown;
}

export interface OutboxEntry {
  seq?: number;
  table: SyncTable;
  row_id: string;
  op: "upsert";
  row: SyncRow;
  queued_at: string;
}

export interface RejectedChange {
  seq?: number;
  table: string;
  row_id: string | null;
  row: SyncRow;
  reason: string;
  rejected_at: string;
}

export interface MetaEntry {
  key: string;
  value: unknown;
}

export class SparkDB extends Dexie {
  areas!: Table<SyncRow, string>;
  trackers!: Table<SyncRow, string>;
  metrics!: Table<SyncRow, string>;
  nodes!: Table<SyncRow, string>;
  tasks!: Table<SyncRow, string>;
  events!: Table<SyncRow, string>;
  outbox!: Table<OutboxEntry, number>;
  rejected!: Table<RejectedChange, number>;
  meta!: Table<MetaEntry, string>;

  constructor(name = "spark") {
    super(name);
    this.version(1).stores({
      areas: "id, sort_order, updated_at",
      trackers: "id, area_id, sort_order, updated_at",
      metrics: "id, tracker_id, supersedes, updated_at",
      nodes: "id, type, status, created_at, updated_at",
      tasks: "id, due_date, starts_on, status, updated_at",
      events: "id, ts, kind, metric_id, task_id, [metric_id+ts], updated_at",
      outbox: "++seq, [table+row_id]",
      rejected: "++seq",
      meta: "key",
    });
  }

  table_(name: SyncTable): Table<SyncRow, string> {
    return this[name];
  }
}

let instance: SparkDB | null = null;

/** The app's database (one per page). Tests create their own SparkDB instead. */
export function getDB(): SparkDB {
  instance ??= new SparkDB();
  return instance;
}

export async function getMeta<T>(db: SparkDB, key: string): Promise<T | undefined> {
  return (await db.meta.get(key))?.value as T | undefined;
}

export async function setMeta(db: SparkDB, key: string, value: unknown): Promise<void> {
  await db.meta.put({ key, value });
}
