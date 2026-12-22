/**
 * The on-device store (ARCHITECTURE.md §4): Dexie mirrors of the synced tables, the outbox
 * of local writes waiting to sync, captured files waiting to upload (P2-09), a few keys in
 * `meta` (the pull cursor, this device's id), and changes the laptop refused, kept aside
 * for the "needs a look" state (D-036).
 *
 * Only the repository layer (repo.ts), the sync engine (sync.ts) and its file uploads
 * (files.ts) write here.
 */

import { Dexie, type Table } from "dexie";

/** The tables the phone can write and that sync (D-045; edges and attachments from P2-02). */
export const SYNC_TABLES = [
  "areas",
  "trackers",
  "metrics",
  "nodes",
  "edges",
  "attachments",
  "tasks",
  "events",
] as const;
export type SyncTable = (typeof SYNC_TABLES)[number];

/**
 * Every table a pull fills: the ones above, plus tables only the laptop writes, which the
 * device reads but never queues (calendar events from Google, P3-01, D-097).
 */
export const PULL_TABLES = [...SYNC_TABLES, "calendar_events"] as const;
export type PullTable = (typeof PULL_TABLES)[number];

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

/** A captured file waiting to upload (lib/files.ts, P2-09), keyed by its attachment's id. */
export interface StoredFile {
  id: string;
  blob: Blob;
  name: string;
  added_at: string;
  /** Why the laptop refused it (it's in `rejected` too, and isn't retried). */
  refused?: string;
}

export interface MetaEntry {
  key: string;
  value: unknown;
}

/** The `meta` key holding the pull cursor (lib/sync.ts). */
export const PULL_CURSOR_KEY = "pull_cursor";

export class SparkDB extends Dexie {
  areas!: Table<SyncRow, string>;
  trackers!: Table<SyncRow, string>;
  metrics!: Table<SyncRow, string>;
  nodes!: Table<SyncRow, string>;
  edges!: Table<SyncRow, string>;
  attachments!: Table<SyncRow, string>;
  tasks!: Table<SyncRow, string>;
  events!: Table<SyncRow, string>;
  calendar_events!: Table<SyncRow, string>;
  files!: Table<StoredFile, string>;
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
    // Phase 2: links and attachment metadata sync too. The pull cursor starts over, so rows
    // of the newly synced tables that the laptop already had come down; re-pulling the rest
    // is harmless (last-write-wins).
    this.version(2)
      .stores({
        edges: "id, src, dst, status, updated_at",
        attachments: "id, node_id, updated_at",
      })
      .upgrade((tx) => tx.table("meta").delete(PULL_CURSOR_KEY));
    // P2-09: captured files wait here until they upload (lib/files.ts).
    this.version(3).stores({ files: "id" });
    // P3-01: Google Calendar events, read only (the laptop writes them; D-097). The laptop has
    // none before P3-11, so the pull cursor doesn't need to start over.
    this.version(4).stores({ calendar_events: "id, starts_at, start_date, updated_at" });
  }

  table_(name: PullTable): Table<SyncRow, string> {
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
