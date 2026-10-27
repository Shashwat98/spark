import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { type SyncRow, getDB } from "../../lib/db";
import { MORE_ID, type Placed, nudge } from "../../lib/graphLayout";
import { currentToast } from "../../lib/toast";
import { dismissWithUndo, keepWithUndo } from "../note/actions";
import { labelParts, nodeLabel } from "./graph/scene";
import { nearestSnap, searchTitles, snapHeight } from "./logic";
import { NO_FILTERS, chipLabels, graphFilters, validateBrainSearch } from "./state";
import { type BrainRows, buildAround, buildEverything } from "./useBrain";

const NOW = new Date("2026-10-27T12:00:00Z");
const ago = (days: number) => new Date(NOW.getTime() - days * 86_400_000).toISOString();

function node(id: string, patch: Partial<SyncRow> = {}): SyncRow {
  return {
    id,
    type: "note",
    title: id,
    body: null,
    status: "active",
    area_id: null,
    metadata: {},
    created_at: ago(10),
    updated_at: ago(10),
    deleted_at: null,
    origin_device: "laptop",
    ...patch,
  } as SyncRow;
}

function edge(src: string, dst: string, patch: Partial<SyncRow> = {}): SyncRow {
  return {
    id: `${src}>${dst}`,
    src,
    dst,
    type: "relates_to",
    status: "manual",
    created_at: ago(5),
    updated_at: ago(5),
    deleted_at: null,
    origin_device: "laptop",
    ...patch,
  } as SyncRow;
}

const brain = (): BrainRows => ({
  nodes: [
    node("idea", { type: "idea", title: "Magnetic sail at L1", created_at: ago(2) }),
    node("old-idea", { type: "idea", created_at: ago(30) }),
    node("wind", { type: "topic", title: "Solar wind" }),
    node("paper", { type: "source", title: "Sail thrust", metadata: { site: "arXiv", year: 2026 } }),
    node("attn", { title: "Attention in plasma waves?" }),
    node("journal", { type: "journal_entry", created_at: "2026-10-14T10:00:00Z" }),
  ],
  edges: [
    edge("idea", "wind"),
    edge("idea", "paper", { status: "kept" }),
    edge("journal", "idea", { type: "mentions" }),
    edge("idea", "attn", { status: "suggested", score: 0.8, reason: "Both couple a field to a plasma." }),
  ],
  areas: [],
});

describe("the Brain's search params", () => {
  it("keep a node and the Everything view, and nothing else", () => {
    expect(validateBrainSearch({ node: "n1", view: "everything", other: 1 })).toEqual({ node: "n1", view: "everything" });
    expect(validateBrainSearch({ node: "", view: "around" })).toEqual({});
  });
});

describe("filters", () => {
  it("turn chips into the graph's filters: notes take people, days become a date", () => {
    const f = graphFilters({ types: ["note", "source"], areas: ["a1"], days: 7 }, NOW);
    expect([...f.types!].sort()).toEqual(["note", "person", "source"]);
    expect([...f.areas!]).toEqual(["a1"]);
    expect(f.since!.toISOString()).toBe(ago(7));
    expect(graphFilters(NO_FILTERS, NOW)).toEqual({ types: null, areas: null, since: null });
  });

  it("label the chips as SCREENS writes them", () => {
    const areas = new Map([["a1", "Learning"], ["a2", "Music"]]);
    expect(chipLabels(NO_FILTERS, areas)).toEqual({ types: "All types", areas: "All areas", time: "All time" });
    expect(chipLabels({ types: ["idea", "topic"], areas: ["a1"], days: 90 }, areas)).toEqual({
      types: "Ideas + 1",
      areas: "Learning",
      time: "Last 90 days",
    });
  });
});

describe("the graph around a node", () => {
  it("opens on the newest idea, and falls back to it from a missing node", () => {
    const rows = brain();
    expect(buildAround(rows, null, {}, { desktop: false, expanded: false, now: NOW }).centerId).toBe("idea");
    expect(buildAround(rows, "gone", {}, { desktop: false, expanded: false, now: NOW }).centerId).toBe("idea");
    expect(buildAround(rows, "wind", {}, { desktop: false, expanded: false, now: NOW }).centerId).toBe("wind");
  });

  it("draws the suggestion dashed at 12 o'clock and the links solid", () => {
    const { scene } = buildAround(brain(), "idea", {}, { desktop: false, expanded: false, now: NOW });
    const kinds = Object.fromEntries(scene!.edges.map((e) => [e.id, e.kind]));
    expect(kinds).toEqual({ "attn|idea": "suggested", "idea|wind": "kept", "idea|paper": "kept", "idea|journal": "kept" });
    const attn = scene!.nodes.find((n) => n.id === "attn")!;
    expect(attn).toMatchObject({ role: "suggested", edgeId: "idea>attn" });
    expect(attn.y).toBeLessThan(0);
    expect(Math.abs(attn.x)).toBeLessThan(1);
  });

  it("has nothing to draw in an empty brain", () => {
    expect(buildAround({ nodes: [], edges: [], areas: [] }, null, {}, { desktop: false, expanded: false })).toEqual({
      centerId: null,
      graph: null,
      scene: null,
    });
  });
});

describe("labels", () => {
  it("write journal entries by date and papers with their site (and year on desktop)", () => {
    expect(labelParts(node("j", { type: "journal_entry", created_at: "2026-10-14T10:00:00Z" }), false)).toEqual({
      text: "Journal · 14 Oct",
      suffix: null,
    });
    const paper = node("p", { type: "source", title: "Sail thrust", metadata: { site: "arXiv", year: 2026 } });
    expect(labelParts(paper, false)).toEqual({ text: "Sail thrust", suffix: "arXiv" });
    expect(labelParts(paper, true)).toEqual({ text: "Sail thrust", suffix: "arXiv 2026" });
  });

  it("name each button '{Type}: {title}'", () => {
    const { scene } = buildAround(brain(), "idea", {}, { desktop: true, expanded: false, now: NOW });
    expect(scene!.nodes.map(nodeLabel)).toContain("Topic: Solar wind");
    expect(nodeLabel({ ...scene!.nodes[0]!, id: MORE_ID, title: "+8 more" })).toBe("8 more linked, not shown");
  });
});

describe("Everything", () => {
  it("shows every brain node, clustered, without suggestions", () => {
    const scene = buildEverything(brain(), {}, false, NOW);
    expect(scene.mode).toBe("everything");
    expect(scene.nodes.map((n) => n.id).sort()).toEqual(["attn", "idea", "journal", "old-idea", "paper", "wind"]);
    expect(scene.edges.every((e) => e.kind === "second")).toBe(true);
    expect(scene.edges).toHaveLength(3);
    expect(scene.clusters.find((c) => c.members.includes("old-idea"))!.label).toBe("Not linked yet");
  });
});

describe("search", () => {
  const nodes = [
    node("a", { title: "Plasma propulsion notes", created_at: ago(9) }),
    node("b", { title: "Waves in a plasma", created_at: ago(1) }),
    node("c", { title: "Solar wind", created_at: ago(3) }),
  ];

  it("ranks titles that start with the words first, then the newest", () => {
    expect(searchTitles(nodes, "plasma").map((n) => n.id)).toEqual(["a", "b"]);
  });

  it("lists the newest nodes while nothing is typed", () => {
    expect(searchTitles(nodes, "  ").map((n) => n.id)).toEqual(["b", "c", "a"]);
  });
});

describe("the sheet's snaps", () => {
  it("are 120, 326 and 90% of the room, and a drag lands on the nearest", () => {
    expect([snapHeight("peek", 738), snapHeight("default", 738), snapHeight("full", 738)]).toEqual([120, 326, 738 * 0.9]);
    expect(nearestSnap(200, 738)).toBe("peek");
    expect(nearestSnap(400, 738)).toBe("default");
    expect(nearestSnap(600, 738)).toBe("full");
  });
});

describe("the nudge keeps faint nodes off labels", () => {
  it("moves a 2-hop node out from under a label", () => {
    const placed: Placed[] = [
      { id: "c", role: "center", x: 0, y: 0, size: 48, labelled: true, order: 0 },
      { id: "x", role: "second", x: 30, y: 40, size: 12, labelled: false, order: 1 },
    ];
    const x = nudge(placed, 60).find((p) => p.id === "x")!;
    expect(Math.hypot(x.x - 30, x.y - 40)).toBeGreaterThan(0);
    expect(x.y - (24 + 16)).toBeGreaterThanOrEqual(18 + 9 - 0.01);
  });
});

describe("keep and dismiss from the graph, offline", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.nodes.clear(), db.edges.clear(), db.outbox.clear()]);
    const rows = brain();
    await db.nodes.bulkPut(rows.nodes);
    await db.edges.bulkPut(rows.edges);
  });

  const around = async () => {
    const db = getDB();
    const rows = { nodes: await db.nodes.toArray(), edges: await db.edges.toArray(), areas: [] };
    return buildAround(rows, "idea", {}, { desktop: false, expanded: false }).scene!;
  };

  it("keeping turns the dashed line solid, queues the change, and Undo brings it back", async () => {
    await keepWithUndo("idea>attn");
    const scene = await around();
    expect(scene.edges.find((e) => e.id === "attn|idea")!.kind).toBe("kept");
    expect(scene.nodes.find((n) => n.id === "attn")!.role).toBe("first");
    expect(await getDB().outbox.count()).toBe(1);
    expect(currentToast()?.text).toBe("Linked");

    currentToast()!.undo!();
    await new Promise((r) => setTimeout(r, 20));
    expect((await getDB().edges.get("idea>attn"))!.status).toBe("suggested");
  });

  it("dismissing takes the suggestion out of the graph", async () => {
    await dismissWithUndo("idea>attn");
    const scene = await around();
    expect(scene.nodes.some((n) => n.id === "attn")).toBe(false);
    expect((await getDB().edges.get("idea>attn"))!.status).toBe("dismissed");
    expect(currentToast()?.text).toBe("Dismissed");
  });
});
