import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { type SyncRow, getDB } from "./db";
import {
  authorsLine,
  chipText,
  dismissMatch,
  keepMatch,
  newCount,
  paperSource,
  researchCaption,
  researchMatches,
} from "./research";
import { currentToast } from "./toast";

const NOW = new Date("2026-10-27T12:00:00Z");
const ago = (minutes: number) => new Date(NOW.getTime() - minutes * 60_000).toISOString();

function node(id: string, patch: Partial<SyncRow> = {}): SyncRow {
  return {
    id,
    type: "idea",
    title: id,
    status: "active",
    metadata: {},
    created_at: ago(1000),
    updated_at: ago(1000),
    deleted_at: null,
    origin_device: "laptop",
    ...patch,
  } as SyncRow;
}

const paper = (id: string, patch: Partial<SyncRow> = {}) =>
  node(id, {
    type: "source",
    title: `Paper ${id}`,
    status: "suggested",
    source_url: `https://arxiv.org/abs/${id}`,
    metadata: { site: "arXiv", year: 2026, authors: ["A. Rivera", "K. Sato", "M. Okafor"], radar: { ideas: ["sail"] } },
    ...patch,
  });

function match(id: string, src: string, dst: string, patch: Partial<SyncRow> = {}): SyncRow {
  return {
    id,
    src,
    dst,
    type: "relates_to",
    status: "suggested",
    reason: "Both ask how a field couples to a plasma.",
    score: 0.8,
    expires_at: new Date(NOW.getTime() + 30 * 86_400_000).toISOString(),
    created_at: ago(60),
    updated_at: ago(60),
    deleted_at: null,
    origin_device: "laptop",
    ...patch,
  } as SyncRow;
}

const rows = () => ({
  nodes: [
    node("sail", { title: "Magnetic sail at L1" }),
    node("note", { type: "note" }),
    paper("p1"),
    paper("p2"),
    paper("p3", { status: "active" }),
    paper("p4"),
    paper("p5"),
    node("mine", { type: "source", status: "active" }),
  ],
  edges: [
    match("m1", "p1", "sail", { created_at: ago(10) }),
    match("m2", "p2", "sail", { created_at: ago(20) }),
    match("m3", "p3", "sail", { status: "kept" }),
    match("m4", "p4", "sail", { status: "dismissed" }),
    match("m5", "p5", "sail", { expires_at: ago(1) }), // faded
    match("m6", "p1", "note"), // not an idea
    match("m7", "mine", "sail"), // your own source: a suggested link, not a match
  ],
});

describe("research matches on the device", () => {
  it("are the radar's papers matched to ideas, newest first, faded ones left out", () => {
    const { nodes, edges } = rows();
    const found = researchMatches(new Map(nodes.map((n) => [n.id, n])), edges, NOW);
    expect(found.map((m) => [m.edge.id, m.state])).toEqual([
      ["m1", "new"],
      ["m2", "new"],
      ["m3", "kept"],
      ["m4", "dismissed"],
    ]);
    expect(newCount(found)).toBe(2);
  });

  it("read as SCREENS writes them", () => {
    expect(chipText(3)).toBe("Research · 3 new");
    expect(chipText(0)).toBe("Research");
    expect(paperSource(paper("x"))).toBe("arXiv · 2026");
    expect(authorsLine(paper("x"))).toBe("A. Rivera, K. Sato et al.");
  });

  it("say when the radar last looked, also with the laptop away", () => {
    const night = { at: ago(600), trigger: "nightly" };
    expect(researchCaption(night, false, NOW)).toBe("New papers related to your ideas · checked overnight");
    expect(researchCaption({ at: ago(120), trigger: "manual" }, false, NOW)).toMatch(/^New papers related to your ideas · checked 2/);
    expect(researchCaption(null, false, NOW)).toBe("New papers related to your ideas · not checked yet");
    expect(researchCaption({ at: "2026-10-14T03:00:00Z", trigger: "nightly" }, true, NOW)).toBe(
      "Last checked 14 Oct · new matches when the laptop’s back",
    );
  });
});

describe("keep and dismiss, offline", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.nodes.clear(), db.edges.clear(), db.outbox.clear()]);
    const { nodes, edges } = rows();
    await db.nodes.bulkPut(nodes);
    await db.edges.bulkPut(edges);
  });

  const first = async () => {
    const db = getDB();
    const nodes = await db.nodes.toArray();
    return researchMatches(new Map(nodes.map((n) => [n.id, n])), await db.edges.toArray(), NOW)[0]!;
  };

  it("keeping brings the paper into the brain, linked to its idea; Undo puts it back", async () => {
    await keepMatch(await first());
    const db = getDB();
    expect((await db.nodes.get("p1"))!.status).toBe("active");
    expect((await db.edges.get("m1"))!.status).toBe("kept");
    expect(await db.outbox.count()).toBe(2);
    expect(currentToast()?.text).toBe("Added to your brain");

    currentToast()!.undo!();
    await new Promise((r) => setTimeout(r, 30));
    expect((await db.nodes.get("p1"))!.status).toBe("suggested");
    expect((await db.edges.get("m1"))!.status).toBe("suggested");
  });

  it("dismissing keeps the paper out, and Undo brings the match back", async () => {
    await dismissMatch(await first());
    const db = getDB();
    expect((await db.edges.get("m1"))!.status).toBe("dismissed");
    expect((await db.nodes.get("p1"))!.status).toBe("suggested");
    expect(currentToast()?.text).toBe("Dismissed");

    currentToast()!.undo!();
    await new Promise((r) => setTimeout(r, 30));
    expect((await db.edges.get("m1"))!.status).toBe("suggested");
  });
});
