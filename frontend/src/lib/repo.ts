/**
 * The repository layer (CLAUDE.md conventions): every read and write of synced data goes
 * through here, never straight to the API. A write saves the row and queues it in the
 * outbox in one Dexie transaction, so a change can't be saved without being queued, or
 * queued without being saved. Works offline; the sync engine sends the outbox later.
 */

import { type OutboxEntry, type SparkDB, type SyncRow, type SyncTable, getDB, getMeta, setMeta } from "./db";
import { newId } from "./ids";

const DEVICE_KEY = "origin_device";

/** This device's name in `origin_device`: "phone-1a2b3c" or "web-1a2b3c" (DATA_MODEL). */
export async function deviceName(db: SparkDB = getDB()): Promise<string> {
  const saved = await getMeta<string>(db, DEVICE_KEY);
  if (saved) return saved;
  const kind =
    typeof navigator !== "undefined" && /Android|iPhone|iPad/i.test(navigator.userAgent) ? "phone" : "web";
  const name = `${kind}-${newId().slice(-6)}`;
  await setMeta(db, DEVICE_KEY, name);
  return name;
}

/**
 * An `updated_at` that's later than the row's previous one, even within the same
 * millisecond, so last-write-wins always prefers the newer local edit.
 */
export function nextTimestamp(previous: string | null | undefined, now: Date = new Date()): string {
  const before = previous ? Date.parse(previous) : Number.NEGATIVE_INFINITY;
  return new Date(Math.max(now.getTime(), before + 1)).toISOString();
}

async function queue(db: SparkDB, table: SyncTable, row: SyncRow): Promise<void> {
  const queued_at = new Date().toISOString();
  const existing = await db.outbox.where("[table+row_id]").equals([table, row.id]).first();
  if (existing) {
    // A newer edit replaces the queued row in place (rows sync whole, D-011). Keeping its
    // place matters: a metric's new version must reach the laptop after the metric it
    // supersedes, so a row must never jump behind rows queued after it was created.
    await db.outbox.update(existing.seq!, { row, queued_at });
  } else {
    const entry: OutboxEntry = { table, row_id: row.id, op: "upsert", row, queued_at };
    await db.outbox.add(entry);
  }
}

/** Create a row with a new client id and queue it. */
export async function create<T extends Record<string, unknown>>(
  table: SyncTable,
  fields: T,
  db: SparkDB = getDB(),
): Promise<SyncRow & T> {
  const origin = await deviceName(db);
  const now = new Date().toISOString();
  const row = {
    ...fields,
    id: newId(),
    created_at: now,
    updated_at: now,
    deleted_at: null,
    origin_device: origin,
  } as SyncRow & T;
  await db.transaction("rw", db.table_(table), db.outbox, async () => {
    await db.table_(table).add(row);
    await queue(db, table, row);
  });
  return row;
}

/**
 * Write a whole row whose id and times are fixed by what it's derived from (a [[link]]'s
 * mention, D-072), and queue it. The laptop derives the identical row, so the two match.
 */
export async function putDerived(table: SyncTable, row: SyncRow, db: SparkDB = getDB()): Promise<SyncRow> {
  await db.transaction("rw", db.table_(table), db.outbox, async () => {
    await db.table_(table).put(row);
    await queue(db, table, row);
  });
  return row;
}

/** Change some fields of a row and queue it. */
export async function update(
  table: SyncTable,
  id: string,
  patch: Record<string, unknown>,
  db: SparkDB = getDB(),
): Promise<SyncRow> {
  const origin = await deviceName(db);
  return db.transaction("rw", db.table_(table), db.outbox, async () => {
    const current = await db.table_(table).get(id);
    if (!current) throw new Error(`${table} ${id} isn't on this device`);
    const row: SyncRow = {
      ...current,
      ...patch,
      id,
      updated_at: nextTimestamp(current.updated_at),
      origin_device: origin,
    };
    await db.table_(table).put(row);
    await queue(db, table, row);
    return row;
  });
}

/** Tombstone a row (no hard deletes on synced tables) and queue it. Undo = restore(). */
export async function remove(table: SyncTable, id: string, db: SparkDB = getDB()): Promise<SyncRow> {
  return update(table, id, { deleted_at: new Date().toISOString() }, db);
}

/** Clear a tombstone (Undo). */
export async function restore(table: SyncTable, id: string, db: SparkDB = getDB()): Promise<SyncRow> {
  return update(table, id, { deleted_at: null }, db);
}

/** A live row, or undefined if it's missing or tombstoned. */
export async function get(table: SyncTable, id: string, db: SparkDB = getDB()): Promise<SyncRow | undefined> {
  const row = await db.table_(table).get(id);
  return row && !row.deleted_at ? row : undefined;
}

/** All live rows of a table. Screens build richer queries on top of this (P1-14 on). */
export async function all(table: SyncTable, db: SparkDB = getDB()): Promise<SyncRow[]> {
  return db.table_(table).filter((row) => !row.deleted_at).toArray();
}
