import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { blankDraft } from "../features/capture/store";
import { saveCapture } from "../features/capture/save";
import { type SyncRow, getDB } from "./db";
import { confirmLog, dismissLog, proposalLabel, proposedLogs } from "./quickLogs";
import { findRelated, pickRelated, relatedQuery } from "./related";

const T = "2026-10-27T18:00:00.000Z";
const row = (fields: Record<string, unknown>) =>
  ({ created_at: T, updated_at: T, deleted_at: null, origin_device: "laptop", server_seq: 1, ...fields }) as SyncRow;

const guitar = row({ id: "g", name: "Guitar", archived_at: null });
const practice = row({ id: "m1", tracker_id: "g", name: "Practice", type: "duration", unit: null, archived_at: null });
const felt = row({ id: "m2", tracker_id: "g", name: "How it went", type: "scale", unit: null, archived_at: null });
const quick = row({ id: "q", kind: "quick_log", ts: T, value_text: "Played guitar for half an hour", payload: {} });
const proposed = (id: string, metric: string, value: number, extra: Record<string, unknown> = {}) =>
  row({ id, kind: "metric_log", ts: T, metric_id: metric, value_num: value, value_text: null, payload: { status: "proposed", source_quick_log: "q" }, ...extra });

describe("proposed logs", () => {
  it("read as 'Guitar · 30 min?', with the metric when the tracker has several", () => {
    expect(proposalLabel(proposed("p", "m1", 1800), practice, guitar, 1)).toBe("Guitar · 30 min?");
    expect(proposalLabel(proposed("p", "m2", 4), felt, guitar, 2)).toBe("Guitar · How it went · 4 of 5?");
  });

  it("are only the live proposed ones, with their quick log", () => {
    const confirmed = row({ ...proposed("c", "m1", 600), payload: { status: "confirmed", source_quick_log: "q" } });
    const gone = proposed("x", "m1", 600, { deleted_at: T });
    const shown = proposedLogs([quick, proposed("p", "m1", 1800), confirmed, gone], [practice], [guitar]);
    expect(shown.map((p) => [p.event.id, p.label, p.quickLog?.id])).toEqual([["p", "Guitar · 30 min?", "q"]]);
  });
});

describe("deciding them on the device", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.events.clear(), db.outbox.clear(), db.edges.clear(), db.nodes.clear()]);
  });

  it("confirm makes it a log; Not quite drops it; both sync", async () => {
    const db = getDB();
    await db.events.bulkPut([quick, proposed("p1", "m1", 1800), proposed("p2", "m2", 4)]);
    const [first, second] = proposedLogs(await db.events.toArray(), [practice, felt], [guitar]);

    await confirmLog(first!);
    await dismissLog(second!);

    expect((await db.events.get(first!.event.id))!.payload).toEqual({ status: "confirmed", source_quick_log: "q" });
    expect((await db.events.get(second!.event.id))!.deleted_at).not.toBeNull();
    expect(proposedLogs(await db.events.toArray(), [practice, felt], [guitar])).toEqual([]);
    expect((await db.outbox.toArray()).filter((c) => c.table === "events")).toHaveLength(2);
  });

  it("a capture saved with chosen links links them, and Undo takes them back", async () => {
    const db = getDB();
    const draft = { ...blankDraft("thought"), main: "Sails could ride the wind at L1", links: [{ id: "sail", title: "Magnetic sail" }] };
    const undo = await saveCapture(draft);
    const [edge] = await db.edges.toArray();
    expect(edge).toMatchObject({ dst: "sail", type: "relates_to", status: "manual" });
    await undo();
    expect((await db.edges.get(edge!.id))!.deleted_at).not.toBeNull();
  });
});

describe("Link it to these?", () => {
  it("asks after 12 characters of a thought, or a shared link's title at once", () => {
    expect(relatedQuery("thought", "short one", null)).toBeNull();
    expect(relatedQuery("thought", "  sails at L1 again  ", null)).toBe("sails at L1 again");
    expect(relatedQuery("link", "https://x", "Solar sails")).toBe("Solar sails");
    expect(relatedQuery("link", "https://x", null)).toBeNull();
    expect(relatedQuery("quick_log", "Played guitar for an hour", null)).toBeNull();
  });

  it("shows up to 3 distinct ideas, topics or papers", () => {
    const hit = (node_id: string, node_type: string) =>
      ({ node_id, node_type, title: node_id, chunk_id: "c", kind: "content", seq: 0, locator: null, snippet: "", score: 1 }) as never;
    expect(pickRelated([hit("a", "idea"), hit("a", "idea"), hit("j", "journal_entry"), hit("b", "source"), hit("c", "topic"), hit("d", "idea")]).map((r) => r.id)).toEqual(["a", "b", "c"]);
  });

  it("polls the laptop's search until it's done", async () => {
    let reads = 0;
    const fetchImpl = (async (url: string) => {
      const done = url !== "/api/search" && ++reads > 1;
      const body = { job_id: "j", status: done ? "done" : "queued", query: "q", results: done ? [{ node_id: "a", node_type: "idea", title: "Sails" }] : [] };
      return new Response(JSON.stringify(body), { status: 200 });
    }) as unknown as typeof fetch;
    expect(await findRelated("sails at L1 again", fetchImpl)).toEqual([{ id: "a", title: "Sails", type: "idea" }]);
    expect(reads).toBe(2);
  });
});
