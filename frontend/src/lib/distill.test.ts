import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { type SyncRow, getDB } from "./db";
import {
  distillInputs,
  distillState,
  dropProposal,
  entryMeta,
  keepProposal,
  proposalsLine,
  requestDistill,
  restoreProposal,
} from "./distill";
import { createEntry } from "./journal";

const T = "2026-10-27T21:00:00.000Z";
const row = (fields: Record<string, unknown>) =>
  ({ created_at: T, updated_at: T, deleted_at: null, origin_device: "laptop", server_seq: 1, ...fields }) as SyncRow;

/** What the laptop's answer looks like once it has synced down. */
async function laptopAnswers(entryId: string, eventId: string) {
  const db = getDB();
  await db.nodes.update(entryId, { metadata: { processed: true, distill: { event_id: eventId, at: "2099-01-01T00:00:00Z", proposals: 2 } } });
  await db.nodes.bulkPut([
    row({ id: "sail", type: "note", title: "Magnetic sail at L1", status: "active", metadata: {} }),
    row({ id: "p1", type: "idea", title: "Build a tiny test coil", body: "Start small.", status: "suggested", private: false, metadata: { distill: { entry_id: entryId } } }),
    row({ id: "p2", type: "note", title: "Drawing has no failure", body: "Paper is safe.", status: "suggested", private: false, metadata: { distill: { entry_id: entryId } } }),
  ]);
  await db.edges.bulkPut([
    row({ id: "d1", src: "p1", dst: entryId, type: "derived_from", status: "suggested" }),
    row({ id: "d2", src: "p2", dst: entryId, type: "derived_from", status: "suggested" }),
    row({ id: "l1", src: "p1", dst: "sail", type: "relates_to", status: "suggested" }),
  ]);
}

async function stateOf(entryId: string) {
  const entry = (await getDB().nodes.get(entryId))!;
  const inputs = await distillInputs([entryId]);
  return distillState(entry, inputs.nodes, inputs.edges, inputs.events);
}

describe("distilling an entry, offline first", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.nodes.clear(), db.edges.clear(), db.events.clear(), db.outbox.clear()]);
  });

  it("asks with a synced event, waits, then shows the laptop's proposals", async () => {
    const entry = await createEntry(new Date(2026, 9, 27, 21));
    expect(entryMeta(await stateOf(entry.id), false)).toBe("Not distilled");

    const event = await requestDistill(entry.id);
    expect(event).toMatchObject({ kind: "distill_requested", node_id: entry.id });
    expect((await getDB().outbox.toArray()).some((c) => c.table === "events")).toBe(true);
    let state = await stateOf(entry.id);
    expect(state).toMatchObject({ pending: true, answered: false, proposals: [] });
    expect(entryMeta(state, false)).toBeNull();

    await laptopAnswers(entry.id, event.id);
    state = await stateOf(entry.id);
    expect(state.pending).toBe(false);
    expect(state.proposals.map((p) => [p.node.id, p.links.map((l) => l.node.title)])).toEqual([
      ["p1", ["Magnetic sail at L1"]],
      ["p2", []],
    ]);
  });

  it("keeps with edits, drops, and undoes either", async () => {
    const entry = await createEntry();
    const event = await requestDistill(entry.id);
    await laptopAnswers(entry.id, event.id);
    const [coil, fear] = (await stateOf(entry.id)).proposals;

    await keepProposal(coil!, { type: "note", title: "A tiny coil first", unlinked: ["sail"] });
    await dropProposal(fear!);
    const db = getDB();
    expect(await db.nodes.get("p1")).toMatchObject({ status: "active", type: "note", title: "A tiny coil first" });
    expect((await db.edges.get("d1"))!.status).toBe("kept");
    expect((await db.edges.get("l1"))!.status).toBe("dismissed"); // removed in Edit
    expect((await db.nodes.get("p2"))!.status).toBe("archived");
    expect((await db.edges.get("d2"))!.status).toBe("dismissed");
    const state = await stateOf(entry.id);
    expect(state.kept).toBe(1);
    expect(state.proposals).toEqual([]);
    expect(entryMeta(state, true)).toBe("1 note kept");

    await restoreProposal(coil!);
    expect(await db.nodes.get("p1")).toMatchObject({ status: "suggested", type: "idea", title: "Build a tiny test coil" });
    expect((await db.edges.get("l1"))!.status).toBe("suggested");
  });
});

describe("the words", () => {
  it("count what's worth keeping, from when it was written", () => {
    const now = new Date(2026, 9, 27, 23);
    expect(proposalsLine(3, new Date(2026, 9, 27, 21).toISOString(), now)).toBe("Three things worth keeping from tonight.");
    expect(proposalsLine(1, new Date(2026, 9, 27, 8).toISOString(), now)).toBe("One thing worth keeping from this morning.");
    expect(proposalsLine(2, new Date(2026, 9, 20, 8).toISOString(), now)).toBe("Two things worth keeping from this entry.");
    expect(entryMeta({ kept: 0, answered: true, pending: false }, true)).toBe("Thought it through with Spark");
    expect(entryMeta({ kept: 3, answered: true, pending: false }, false)).toBe("3 notes kept");
  });
});
