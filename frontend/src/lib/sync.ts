/**
 * The sync engine (ARCHITECTURE.md §4, D-045): push the outbox, then pull what changed.
 * Runs on open, when the app comes back to the foreground, on `online`, every 60 s while
 * the laptop answers, and on "Sync now"; backs off while it doesn't. Feeds the status pill.
 *
 * The network is a `Transport`, so tests drive the engine without a server.
 */

import { liveQuery } from "dexie";

import { setConnection } from "./connection";
import {
  type OutboxEntry,
  type SparkDB,
  SYNC_TABLES,
  type SyncRow,
  type SyncTable,
  getDB,
  getMeta,
  setMeta,
} from "./db";

export const PUSH_BATCH = 500;
export const SYNC_INTERVAL_MS = 60_000;
/** Waits between attempts while the laptop is unreachable, then the last one repeats. */
export const BACKOFF_MS = [5_000, 15_000, 30_000, 60_000, 120_000, 300_000] as const;
const CURSOR_KEY = "pull_cursor";

// ---------------------------------------------------------------- transport

export interface PushResult {
  accepted: string[];
  rejected: { table: string; id: string | null; reason: string }[];
}
export interface PullResult {
  changes: { table: string; row: SyncRow }[];
  cursor: number;
  has_more: boolean;
}
export interface Transport {
  push(changes: { table: string; row: SyncRow }[]): Promise<PushResult>;
  pull(cursor: number): Promise<PullResult>;
}

/** The laptop didn't answer (offline, laptop off, Tailscale down). */
export class Unreachable extends Error {}
/** The laptop answered 401: this device needs to sign in (P1-13). */
export class SignedOut extends Error {}

export function httpTransport(fetchImpl: typeof fetch = (...args) => fetch(...args)): Transport {
  const call = async <T>(url: string, init?: RequestInit): Promise<T> => {
    let response: Response;
    try {
      response = await fetchImpl(url, { credentials: "same-origin", cache: "no-store", ...init });
    } catch (error) {
      throw new Unreachable(String(error));
    }
    if (response.status === 401) throw new SignedOut();
    if (!response.ok) throw new Unreachable(`HTTP ${response.status}`);
    return (await response.json()) as T;
  };
  return {
    push: (changes) =>
      call<PushResult>("/api/sync/push", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ changes }),
      }),
    pull: (cursor) => call<PullResult>(`/api/sync/pull?cursor=${cursor}`),
  };
}

// ---------------------------------------------------------------- push

/** Send the outbox in batches. Returns how many changes were accepted and rejected. */
export async function pushOutbox(db: SparkDB, transport: Transport): Promise<{ accepted: number; rejected: number }> {
  let accepted = 0;
  let rejected = 0;
  for (;;) {
    const sent: OutboxEntry[] = await db.outbox.orderBy("seq").limit(PUSH_BATCH).toArray();
    if (sent.length === 0) break;
    const result = await transport.push(sent.map((entry) => ({ table: entry.table, row: entry.row })));
    const ok = new Set(result.accepted);
    const refused = new Map(result.rejected.map((r) => [`${r.table}:${r.id}`, r.reason]));

    let progress = 0;
    await db.transaction("rw", db.outbox, db.rejected, async () => {
      for (const entry of sent) {
        const reason = refused.get(`${entry.table}:${entry.row_id}`);
        if (ok.has(entry.row_id)) {
          // Only the entry that was sent: a newer edit queued meanwhile stays.
          await db.outbox.delete(entry.seq!);
          accepted++;
          progress++;
        } else if (reason !== undefined) {
          await db.rejected.add({
            table: entry.table,
            row_id: entry.row_id,
            row: entry.row,
            reason,
            rejected_at: new Date().toISOString(),
          });
          await db.outbox.delete(entry.seq!);
          rejected++;
          progress++;
        }
      }
    });
    if (progress === 0) break; // nothing moved: don't loop forever
  }
  return { accepted, rejected };
}

// ---------------------------------------------------------------- pull

const millis = (iso: string | null | undefined) => (iso ? Date.parse(iso) : Number.NEGATIVE_INFINITY);

/**
 * Client-side last-write-wins (ARCHITECTURE §4): the incoming row replaces the local one
 * unless the local one is newer, i.e. an edit made here that hasn't synced yet.
 */
export function incomingWins(local: SyncRow | undefined, incoming: SyncRow): boolean {
  return !local || millis(incoming.updated_at) >= millis(local.updated_at);
}

/** Pull every page since the stored cursor. Each page and its cursor commit together. */
export async function pullChanges(db: SparkDB, transport: Transport): Promise<number> {
  let applied = 0;
  for (;;) {
    const cursor = (await getMeta<number>(db, CURSOR_KEY)) ?? 0;
    const page = await transport.pull(cursor);
    await db.transaction("rw", [...SYNC_TABLES.map((t) => db.table_(t)), db.meta], async () => {
      for (const { table, row } of page.changes) {
        if (!(SYNC_TABLES as readonly string[]).includes(table)) continue; // a later phase's table
        const target = db.table_(table as SyncTable);
        if (incomingWins(await target.get(row.id), row)) {
          await target.put(row);
          applied++;
        }
      }
      await setMeta(db, CURSOR_KEY, page.cursor);
    });
    if (!page.has_more) return applied;
  }
}

export async function pullCursor(db: SparkDB): Promise<number> {
  return (await getMeta<number>(db, CURSOR_KEY)) ?? 0;
}

// ---------------------------------------------------------------- the engine

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

export interface SyncEngineOptions {
  db?: SparkDB;
  transport?: Transport;
  intervalMs?: number;
  backoffMs?: readonly number[];
}

export class SyncEngine {
  private readonly db: SparkDB;
  private readonly transport: Transport;
  private readonly intervalMs: number;
  private readonly backoffMs: readonly number[];
  private running: Promise<void> | null = null;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private failures = 0;
  private stopped = true;
  private cleanups: (() => void)[] = [];
  private rejectedCount = 0;
  private signedOut = false;

  constructor(options: SyncEngineOptions = {}) {
    this.db = options.db ?? getDB();
    this.transport = options.transport ?? httpTransport();
    this.intervalMs = options.intervalMs ?? SYNC_INTERVAL_MS;
    this.backoffMs = options.backoffMs ?? BACKOFF_MS;
  }

  /** Start: sync now, keep the pending count live, and listen for coming back online. */
  start(): void {
    if (!this.stopped) return;
    this.stopped = false;
    const pending = liveQuery(() => this.db.outbox.count()).subscribe({
      next: (count) => setConnection({ pending: count }),
    });
    const rejected = liveQuery(() => this.db.rejected.count()).subscribe({
      next: (count) => {
        this.rejectedCount = count;
        this.showProblem();
      },
    });
    const online = () => void this.syncNow();
    const offline = () => setConnection({ laptopReachable: false, syncing: false });
    const visible = () => {
      if (document.visibilityState === "visible") void this.syncNow();
    };
    window.addEventListener("online", online);
    window.addEventListener("offline", offline);
    document.addEventListener("visibilitychange", visible);
    this.cleanups = [
      () => pending.unsubscribe(),
      () => rejected.unsubscribe(),
      () => window.removeEventListener("online", online),
      () => window.removeEventListener("offline", offline),
      () => document.removeEventListener("visibilitychange", visible),
    ];
    void this.syncNow();
  }

  stop(): void {
    this.stopped = true;
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    this.cleanups.forEach((cleanup) => cleanup());
    this.cleanups = [];
  }

  /** Push then pull, once; concurrent calls share the run in progress. */
  syncNow(): Promise<void> {
    this.running ??= this.run().finally(() => {
      this.running = null;
    });
    return this.running;
  }

  /** The delay before the next automatic run, given how many runs in a row failed. */
  nextDelay(failures: number): number {
    if (failures === 0) return this.intervalMs;
    return this.backoffMs[Math.min(failures, this.backoffMs.length) - 1]!;
  }

  private async run(): Promise<void> {
    if (this.timer) clearTimeout(this.timer);
    const waiting = await this.db.outbox.count();
    setConnection({ syncing: waiting > 0 });
    try {
      await pushOutbox(this.db, this.transport);
      await pullChanges(this.db, this.transport);
      this.failures = 0;
      this.signedOut = false;
      setConnection({ laptopReachable: true, syncing: false });
    } catch (error) {
      setConnection({ syncing: false });
      if (error instanceof SignedOut) {
        this.failures = 0;
        this.signedOut = true;
        setConnection({ laptopReachable: true });
      } else {
        this.failures++;
        setConnection({ laptopReachable: false });
      }
    }
    this.showProblem();
    this.schedule();
  }

  /** The pill's attention line: signing in comes first, then changes needing a look. */
  private showProblem(): void {
    const problem = this.signedOut
      ? "Sign in to sync"
      : this.rejectedCount > 0
        ? `${plural(this.rejectedCount, "change needs", "changes need")} a look`
        : null;
    setConnection({ problem });
  }

  private schedule(): void {
    if (this.stopped) return;
    this.timer = setTimeout(() => void this.syncNow(), this.nextDelay(this.failures));
  }
}

let engine: SyncEngine | null = null;

/** The app's sync engine (started once, in the app shell). */
export function getSyncEngine(): SyncEngine {
  engine ??= new SyncEngine();
  return engine;
}
