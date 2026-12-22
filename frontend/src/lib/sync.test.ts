import "fake-indexeddb/auto";

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { getConnection, setConnection } from "./connection";
import { Dexie } from "dexie";

import { PULL_CURSOR_KEY, SparkDB, type SyncRow } from "./db";
import { create, get, nextTimestamp, remove, restore, update } from "./repo";
import {
  BACKOFF_MS,
  PUSH_BATCH,
  type PullResult,
  type PushResult,
  SYNC_INTERVAL_MS,
  SignedOut,
  SyncEngine,
  type Transport,
  Unreachable,
  httpTransport,
  incomingWins,
  pullChanges,
  pullCursor,
  pushOutbox,
} from "./sync";

let db: SparkDB;
let n = 0;

beforeEach(async () => {
  db = new SparkDB(`test-${++n}`);
  await db.open();
  setConnection({ laptopReachable: null, pending: 0, syncing: false, aiJobs: 0, problem: null });
});

afterEach(async () => {
  db.close();
  await db.delete();
});

/** A transport that accepts everything and records what it was sent. */
function acceptAll(): Transport & { pushes: { table: string; row: SyncRow }[][] } {
  const pushes: { table: string; row: SyncRow }[][] = [];
  return {
    pushes,
    push: async (changes) => {
      pushes.push(changes);
      return { accepted: changes.map((c) => c.row.id), rejected: [] };
    },
    pull: async (cursor) => ({ changes: [], cursor, has_more: false }),
  };
}

const row = (id: string, updated_at: string, extra: Record<string, unknown> = {}): SyncRow => ({
  id,
  created_at: "2026-10-20T08:00:00Z",
  updated_at,
  deleted_at: null,
  origin_device: "laptop",
  ...extra,
});

// ---------------------------------------------------------------- the outbox

describe("repository writes go to the row and the outbox together", () => {
  it("create saves the row and queues it once, with a UUIDv7 id", async () => {
    const event = await create("events", { kind: "quick_log", value_text: "Guitar 30 min" }, db);

    expect(event.id).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
    expect(await db.events.get(event.id)).toEqual(event);
    const outbox = await db.outbox.toArray();
    expect(outbox).toHaveLength(1);
    expect(outbox[0]).toMatchObject({ table: "events", row_id: event.id, op: "upsert", row: event });
    expect(event.origin_device).toMatch(/^(web|phone)-[0-9a-f]{6}$/);
  });

  it("a row is never saved without its outbox entry", async () => {
    db.outbox.hook("creating", () => {
      throw new Error("outbox full");
    });

    await expect(create("areas", { name: "Music" }, db)).rejects.toThrow("outbox full");
    expect(await db.areas.count()).toBe(0);
  });

  it("repeated edits of one row leave one queued entry, the latest", async () => {
    const area = await create("areas", { name: "Music" }, db);
    await update("areas", area.id, { name: "Music & art" }, db);
    await update("areas", area.id, { sort_order: 2 }, db);

    const outbox = await db.outbox.toArray();
    expect(outbox).toHaveLength(1);
    expect(outbox[0]!.row).toMatchObject({ name: "Music & art", sort_order: 2 });
  });

  it("each edit moves updated_at forward, even within one millisecond", () => {
    const now = new Date("2026-10-22T10:00:00.000Z");
    expect(nextTimestamp("2026-10-22T10:00:00.000Z", now)).toBe("2026-10-22T10:00:00.001Z");
    expect(nextTimestamp("2026-10-22T09:00:00.000Z", now)).toBe("2026-10-22T10:00:00.000Z");
    expect(nextTimestamp(null, now)).toBe("2026-10-22T10:00:00.000Z");
  });

  it("delete is a queued tombstone, and Undo restores it", async () => {
    const task = await create("tasks", { title: "Call the bank" }, db);

    await remove("tasks", task.id, db);
    expect(await get("tasks", task.id, db)).toBeUndefined();
    expect((await db.outbox.toArray())[0]!.row.deleted_at).not.toBeNull();

    await restore("tasks", task.id, db);
    expect(await get("tasks", task.id, db)).toBeDefined();
  });
});

// ---------------------------------------------------------------- push

describe("push", () => {
  it("clears accepted changes from the outbox", async () => {
    await create("areas", { name: "Music" }, db);
    await create("areas", { name: "Health" }, db);
    const transport = acceptAll();

    expect(await pushOutbox(db, transport)).toEqual({ accepted: 2, rejected: 0 });
    expect(await db.outbox.count()).toBe(0);
    expect(transport.pushes[0]!.map((c) => c.row.name)).toEqual(["Music", "Health"]);
  });

  it("keeps an edit made while the push was in flight", async () => {
    const area = await create("areas", { name: "Music" }, db);
    const seen: string[] = [];
    const transport: Transport = {
      push: async (changes) => {
        seen.push(...changes.map((c) => String(c.row.name)));
        if (seen.length === 1) await update("areas", area.id, { name: "Edited meanwhile" }, db);
        return { accepted: changes.map((c) => c.row.id), rejected: [] };
      },
      pull: async (cursor) => ({ changes: [], cursor, has_more: false }),
    };

    await pushOutbox(db, transport);

    // The first push cleared only what it sent; the edit made meanwhile went out next.
    expect(seen).toEqual(["Music", "Edited meanwhile"]);
    expect(await db.outbox.count()).toBe(0);
  });

  it("a re-queued row keeps its place, so a new version never goes before what it supersedes", async () => {
    const old = await create("metrics", { name: "Felt", type: "choice" }, db);
    await create("metrics", { name: "Felt", type: "scale", version: 2, supersedes: old.id }, db);
    await update("metrics", old.id, { archived_at: "2026-10-22T10:00:00Z" }, db); // archive the old one

    const transport = acceptAll();
    await pushOutbox(db, transport);

    const order = transport.pushes[0]!.map((c) => [c.row.type, c.row.archived_at ?? null]);
    expect(order).toEqual([
      ["choice", "2026-10-22T10:00:00Z"], // the old metric first, already archived (its latest version)
      ["scale", null],
    ]);
  });

  it("moves rejected changes aside with their reason", async () => {
    const bad = await create("trackers", { name: "Bad", cadence: "weekly" }, db);
    const good = await create("areas", { name: "Good" }, db);
    const transport: Transport = {
      push: async () => ({
        accepted: [good.id],
        rejected: [{ table: "trackers", id: bad.id, reason: "A weekly tracker needs exactly one day." }],
      }),
      pull: async (cursor) => ({ changes: [], cursor, has_more: false }),
    };

    expect(await pushOutbox(db, transport)).toEqual({ accepted: 1, rejected: 1 });
    expect(await db.outbox.count()).toBe(0);
    expect(await db.rejected.toArray()).toMatchObject([
      { table: "trackers", row_id: bad.id, reason: "A weekly tracker needs exactly one day." },
    ]);
  });

  it(`sends at most ${PUSH_BATCH} changes per request`, async () => {
    await db.transaction("rw", db.outbox, async () => {
      for (let i = 0; i < PUSH_BATCH + 20; i++) {
        await db.outbox.add({
          table: "events",
          row_id: `id-${i}`,
          op: "upsert",
          row: row(`id-${i}`, "2026-10-20T08:00:00Z"),
          queued_at: "",
        });
      }
    });
    const transport = acceptAll();

    await pushOutbox(db, transport);

    expect(transport.pushes.map((batch) => batch.length)).toEqual([PUSH_BATCH, 20]);
  });

  it("stops if the laptop acknowledges nothing", async () => {
    await create("areas", { name: "Music" }, db);
    const push = vi.fn(async (): Promise<PushResult> => ({ accepted: [], rejected: [] }));

    await pushOutbox(db, { push, pull: async (c) => ({ changes: [], cursor: c, has_more: false }) });

    expect(push).toHaveBeenCalledTimes(1);
    expect(await db.outbox.count()).toBe(1);
  });
});

// ---------------------------------------------------------------- pull

function pages(...results: PullResult[]): Transport & { cursors: number[] } {
  const cursors: number[] = [];
  return {
    cursors,
    push: async () => ({ accepted: [], rejected: [] }),
    pull: async (cursor) => {
      cursors.push(cursor);
      return results.shift() ?? { changes: [], cursor, has_more: false };
    },
  };
}

describe("pull and the cursor", () => {
  it("follows pages to the end and stores the cursor", async () => {
    const transport = pages(
      { changes: [{ table: "areas", row: row("a1", "2026-10-20T08:00:00Z", { server_seq: 1 }) }], cursor: 1, has_more: true },
      { changes: [{ table: "areas", row: row("a2", "2026-10-20T08:00:00Z", { server_seq: 2 }) }], cursor: 2, has_more: false },
    );

    expect(await pullChanges(db, transport)).toBe(2);
    expect(transport.cursors).toEqual([0, 1]);
    expect(await pullCursor(db)).toBe(2);
    expect(await db.areas.count()).toBe(2);
  });

  it("starts the next pull where the last one ended", async () => {
    await pullChanges(db, pages({ changes: [], cursor: 41, has_more: false }));
    const transport = pages();

    await pullChanges(db, transport);

    expect(transport.cursors).toEqual([41]);
  });

  it("a page and its cursor commit together", async () => {
    db.areas.hook("creating", () => {
      throw new Error("disk full");
    });
    const transport = pages({
      changes: [{ table: "areas", row: row("a1", "2026-10-20T08:00:00Z") }],
      cursor: 7,
      has_more: false,
    });

    await expect(pullChanges(db, transport)).rejects.toThrow("disk full");
    expect(await pullCursor(db)).toBe(0);
  });

  it("skips tables this phase doesn't sync", async () => {
    await pullChanges(
      db,
      pages({
        changes: [{ table: "companion_facts", row: row("f1", "2026-10-20T08:00:00Z") }],
        cursor: 3,
        has_more: false,
      }),
    );
    expect(await pullCursor(db)).toBe(3);
  });

  it("stores links and attachments from the laptop (Phase 2)", async () => {
    await pullChanges(
      db,
      pages({
        changes: [
          { table: "edges", row: row("e1", "2026-10-20T08:00:00Z", { src: "n1", dst: "n2", status: "suggested" }) },
          { table: "attachments", row: row("a1", "2026-10-20T08:00:00Z", { node_id: "n1", sha256: "b".repeat(64) }) },
        ],
        cursor: 5,
        has_more: false,
      }),
    );
    expect((await db.edges.get("e1"))?.status).toBe("suggested");
    expect((await db.attachments.get("a1"))?.node_id).toBe("n1");
  });

  it("stores calendar events from the laptop, read only (Phase 3)", async () => {
    await pullChanges(
      db,
      pages({
        changes: [
          {
            table: "calendar_events",
            row: row("c1", "2026-12-22T08:00:00Z", {
              title: "Dentist",
              all_day: false,
              starts_at: "2026-12-23T18:00:00Z",
              ends_at: "2026-12-23T19:00:00Z",
            }),
          },
        ],
        cursor: 9,
        has_more: false,
      }),
    );
    expect((await db.calendar_events.get("c1"))?.title).toBe("Dentist");
    expect(await db.outbox.count()).toBe(0);
  });

  it("keeping a suggested link offline queues the edge like any other row", async () => {
    await db.edges.put(row("e1", "2026-10-20T08:00:00Z", { src: "n1", dst: "n2", status: "suggested" }));
    await update("edges", "e1", { status: "kept" }, db);
    const [entry] = await db.outbox.toArray();
    expect([entry?.table, entry?.row.status]).toEqual(["edges", "kept"]);
  });
});

describe("upgrading the device store", () => {
  it("version 2 adds edges and attachments, keeps the data and pulls from the start again", async () => {
    const name = `upgrade-${++n}`;
    const v1 = new Dexie(name);
    v1.version(1).stores({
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
    await v1.open();
    await v1.table("areas").put(row("a1", "2026-10-20T08:00:00Z", { name: "Music" }));
    await v1.table("meta").bulkPut([
      { key: PULL_CURSOR_KEY, value: 42 },
      { key: "origin_device", value: "phone-abc123" },
    ]);
    v1.close();

    const upgraded = new SparkDB(name);
    await upgraded.open();
    expect(upgraded.verno).toBe(4);
    expect(await pullCursor(upgraded)).toBe(0);
    expect((await upgraded.areas.get("a1"))?.name).toBe("Music");
    expect((await upgraded.meta.get("origin_device"))?.value).toBe("phone-abc123");
    expect(await upgraded.edges.count()).toBe(0);
    upgraded.close();
    await upgraded.delete();
  });

  it("version 3 adds the files store and keeps the pull cursor", async () => {
    const name = `upgrade-${++n}`;
    const v2 = new Dexie(name);
    v2.version(2).stores({
      areas: "id, sort_order, updated_at",
      trackers: "id, area_id, sort_order, updated_at",
      metrics: "id, tracker_id, supersedes, updated_at",
      nodes: "id, type, status, created_at, updated_at",
      edges: "id, src, dst, status, updated_at",
      attachments: "id, node_id, updated_at",
      tasks: "id, due_date, starts_on, status, updated_at",
      events: "id, ts, kind, metric_id, task_id, [metric_id+ts], updated_at",
      outbox: "++seq, [table+row_id]",
      rejected: "++seq",
      meta: "key",
    });
    await v2.open();
    await v2.table("meta").put({ key: PULL_CURSOR_KEY, value: 42 });
    v2.close();

    const upgraded = new SparkDB(name);
    await upgraded.open();
    expect(await pullCursor(upgraded)).toBe(42);
    expect(await upgraded.files.count()).toBe(0);
    upgraded.close();
    await upgraded.delete();
  });

  it("version 4 adds calendar events, keeps a task's data and the pull cursor (Phase 3)", async () => {
    const name = `upgrade-${++n}`;
    const v3 = new Dexie(name);
    v3.version(3).stores({
      areas: "id, sort_order, updated_at",
      trackers: "id, area_id, sort_order, updated_at",
      metrics: "id, tracker_id, supersedes, updated_at",
      nodes: "id, type, status, created_at, updated_at",
      edges: "id, src, dst, status, updated_at",
      attachments: "id, node_id, updated_at",
      tasks: "id, due_date, starts_on, status, updated_at",
      events: "id, ts, kind, metric_id, task_id, [metric_id+ts], updated_at",
      files: "id",
      outbox: "++seq, [table+row_id]",
      rejected: "++seq",
      meta: "key",
    });
    await v3.open();
    await v3.table("tasks").put(row("t1", "2026-12-20T08:00:00Z", { title: "Scales" }));
    await v3.table("meta").put({ key: PULL_CURSOR_KEY, value: 42 });
    v3.close();

    const upgraded = new SparkDB(name);
    await upgraded.open();
    expect(await pullCursor(upgraded)).toBe(42);
    expect((await upgraded.tasks.get("t1"))?.title).toBe("Scales");
    expect(await upgraded.calendar_events.count()).toBe(0);
    upgraded.close();
    await upgraded.delete();
  });
});

describe("client-side last-write-wins", () => {
  it("an unsynced newer local edit isn't overwritten by an older server copy", async () => {
    await db.areas.put(row("a1", "2026-10-22T10:00:05Z", { name: "Edited here" }));

    await pullChanges(
      db,
      pages({ changes: [{ table: "areas", row: row("a1", "2026-10-22T10:00:00Z", { name: "Old" }) }], cursor: 1, has_more: false }),
    );

    expect((await db.areas.get("a1"))!.name).toBe("Edited here");
  });

  it("a newer server copy replaces the local row", async () => {
    await db.areas.put(row("a1", "2026-10-22T10:00:00Z", { name: "Old" }));

    await pullChanges(
      db,
      pages({ changes: [{ table: "areas", row: row("a1", "2026-10-22T10:05:00.123456Z", { name: "From the laptop" }) }], cursor: 1, has_more: false }),
    );

    expect((await db.areas.get("a1"))!.name).toBe("From the laptop");
  });

  it("a tombstone from the laptop reaches this device", async () => {
    await db.tasks.put(row("t1", "2026-10-22T10:00:00Z", { title: "Call" }));

    await pullChanges(
      db,
      pages({ changes: [{ table: "tasks", row: row("t1", "2026-10-22T11:00:00Z", { title: "Call", deleted_at: "2026-10-22T11:00:00Z" }) }], cursor: 1, has_more: false }),
    );

    expect(await get("tasks", "t1", db)).toBeUndefined();
  });

  it("the same age keeps the server's copy (it's the stored winner)", () => {
    expect(incomingWins(row("a", "2026-10-22T10:00:00Z"), row("a", "2026-10-22T10:00:00.000000Z"))).toBe(true);
  });
});

// ---------------------------------------------------------------- the engine

describe("the engine", () => {
  it("push then pull, and the laptop counts as reachable", async () => {
    await create("events", { kind: "quick_log", value_text: "hi" }, db);
    const engine = new SyncEngine({ db, transport: acceptAll() });

    await engine.syncNow();

    expect(await db.outbox.count()).toBe(0);
    expect(getConnection()).toMatchObject({ laptopReachable: true, syncing: false });
    expect(getConnection().lastSyncedAt).toBeTruthy();
  });

  it("an unreachable laptop keeps the outbox and backs off", async () => {
    await create("events", { kind: "quick_log", value_text: "offline" }, db);
    const engine = new SyncEngine({
      db,
      transport: { push: async () => Promise.reject(new Unreachable()), pull: async () => Promise.reject(new Unreachable()) },
    });

    await engine.syncNow();

    expect(await db.outbox.count()).toBe(1);
    expect(getConnection().laptopReachable).toBe(false);
    expect([0, 1, 2, 6, 9].map((f) => engine.nextDelay(f))).toEqual([
      SYNC_INTERVAL_MS,
      BACKOFF_MS[0],
      BACKOFF_MS[1],
      BACKOFF_MS[5],
      BACKOFF_MS[5],
    ]);
  });

  it("a 401 asks to sign in instead of calling the laptop offline", async () => {
    const engine = new SyncEngine({
      db,
      transport: { push: async () => Promise.reject(new SignedOut()), pull: async () => Promise.reject(new SignedOut()) },
    });

    await engine.syncNow();

    expect(getConnection()).toMatchObject({ laptopReachable: true, signedOut: true });
  });

  it("calls made while a sync runs share it", async () => {
    const transport = acceptAll();
    const pull = vi.spyOn(transport, "pull");
    const engine = new SyncEngine({ db, transport });

    await Promise.all([engine.syncNow(), engine.syncNow(), engine.syncNow()]);

    expect(pull).toHaveBeenCalledTimes(1);
  });
});

describe("the HTTP transport", () => {
  it.each([
    [async () => Promise.reject(new TypeError("Failed to fetch")), Unreachable],
    [async () => new Response("", { status: 401 }), SignedOut],
    [async () => new Response("", { status: 502 }), Unreachable],
  ])("maps failures (%#)", async (fetchImpl, kind) => {
    await expect(httpTransport(fetchImpl as typeof fetch).pull(0)).rejects.toBeInstanceOf(kind);
  });

  it("calls the sync endpoints with the cookie", async () => {
    const fetchImpl = vi.fn(async () => Response.json({ changes: [], cursor: 5, has_more: false }));

    await httpTransport(fetchImpl as unknown as typeof fetch).pull(5);

    expect(fetchImpl).toHaveBeenCalledWith(
      "/api/sync/pull?cursor=5",
      expect.objectContaining({ credentials: "same-origin" }),
    );
  });
});
