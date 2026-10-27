import { describe, expect, it } from "vitest";

import type { SyncRow } from "./db";
import type { LocalGraph } from "./graph";
import {
  DESKTOP,
  MOBILE,
  MORE_ID,
  type Placed,
  UNLINKED,
  communities,
  nudge,
  overviewLayout,
  radialLayout,
  ringSlots,
} from "./graphLayout";

const node = (id: string, type = "note", title = id): SyncRow => ({ id, type, title }) as unknown as SyncRow;

function graph(parts: Partial<LocalGraph> & { first: SyncRow[] }): LocalGraph {
  return {
    center: node("c", "idea"),
    suggested: new Set(),
    more: 0,
    second: [],
    via: new Map(),
    edges: [],
    ...parts,
  };
}

const at = (placed: Placed[], id: string) => placed.find((p) => p.id === id)!;
const angle = (p: Placed) => ((Math.atan2(p.y, p.x) * 180) / Math.PI + 450) % 360; // 0 = 12 o'clock, clockwise
const dist = (a: Placed, b: Placed) => Math.hypot(a.x - b.x, a.y - b.y);

describe("Around this: the radial layout", () => {
  it("puts the selected node at the centre and the ring 105–120 px out on mobile", () => {
    const placed = radialLayout(graph({ first: ["a", "b", "c2", "d", "e"].map((id) => node(id)) }));
    expect(at(placed, "c")).toMatchObject({ x: 0, y: 0, role: "center", size: 48 });
    for (const p of placed.filter((q) => q.role === "first")) {
      expect(Math.hypot(p.x, p.y)).toBeGreaterThanOrEqual(104.9);
      expect(Math.hypot(p.x, p.y)).toBeLessThanOrEqual(120.1);
    }
  });

  it("gives the 12 o'clock slot to a suggestion", () => {
    const s = node("s");
    const placed = radialLayout(graph({ first: [s, node("a"), node("b"), node("d")], suggested: new Set(["s"]) }));
    expect(angle(at(placed, "s"))).toBeCloseTo(0, 5);
    expect(at(placed, "s")).toMatchObject({ role: "suggested", labelled: true });
  });

  it("centres several suggestions on 12 o'clock", () => {
    const first = ["s1", "s2", "s3", "a", "b", "d"].map((id) => node(id));
    const placed = radialLayout(graph({ first, suggested: new Set(["s1", "s2", "s3"]) }));
    const step = 360 / 7;
    expect(angle(at(placed, "s2"))).toBeCloseTo(0, 5);
    expect(angle(at(placed, "s1"))).toBeCloseTo(360 - step, 5);
    expect(angle(at(placed, "s3"))).toBeCloseTo(step, 5);
  });

  it("draws the canvas mockup's arrangement: topic left of the suggestion, paper right, 6 o'clock free", () => {
    const first = [node("s"), node("j", "journal_entry"), node("n"), node("p", "source"), node("t", "topic")];
    const placed = radialLayout(graph({ first, suggested: new Set(["s"]) }));
    expect(Object.fromEntries(["s", "p", "n", "j", "t"].map((id) => [id, Math.round(angle(at(placed, id)))]))).toEqual({
      s: 0,
      p: 60,
      n: 120,
      j: 240,
      t: 300,
    });
  });

  it("orders the rest clockwise by type: topic, paper, note, journal, goal, idea", () => {
    const first = [node("i", "idea"), node("g", "goal"), node("j", "journal_entry"), node("n", "note"), node("p", "source"), node("t", "topic")];
    const placed = radialLayout(graph({ first }));
    const clockwise = placed.filter((p) => p.role === "first").sort((a, b) => angle(a) - angle(b)).map((p) => p.id);
    expect(clockwise).toEqual(["t", "p", "n", "j", "g", "i"]);
  });

  it("keeps the ranking within a type", () => {
    const first = [node("n1"), node("t1", "topic"), node("n2"), node("n3")];
    const placed = radialLayout(graph({ first }));
    expect(placed.filter((p) => p.role === "first").map((p) => p.id)).toEqual(["t1", "n1", "n2", "n3"]);
  });

  it("adds the +n more cluster to the ring", () => {
    const first = Array.from({ length: 12 }, (_, i) => node(`n${i}`));
    const placed = radialLayout(graph({ first, more: 8 }));
    expect(at(placed, MORE_ID).role).toBe("more");
    expect(placed.filter((p) => p.role !== "second")).toHaveLength(14);
  });

  it("puts a 2-hop node reached through two neighbours between them", () => {
    const first = [node("s"), node("j", "journal_entry"), node("n"), node("p", "source"), node("t", "topic")];
    const placed = radialLayout(
      graph({ first, suggested: new Set(["s"]), second: [node("x")], via: new Map([["x", ["t", "j"]]]) }),
    );
    expect(angle(at(placed, "x"))).toBeCloseTo(270, 0);
    for (const parent of ["t", "j"]) {
      const d = dist(at(placed, "x"), at(placed, parent));
      expect(d).toBeGreaterThanOrEqual(60);
      expect(d).toBeLessThanOrEqual(90);
    }
  });

  it("fans 2-hop nodes 60–90 px beyond their parent, within ±25°", () => {
    const a = node("a");
    const kids = ["x", "y", "z"].map((id) => node(id));
    const placed = radialLayout(
      graph({ first: [a, node("b"), node("d"), node("e")], second: kids, via: new Map(kids.map((k) => [k.id, ["a"]])) }),
    );
    const parent = at(placed, "a");
    const out = Math.atan2(parent.y, parent.x);
    for (const id of ["x", "y", "z"]) {
      const p = at(placed, id);
      expect(p).toMatchObject({ role: "second", labelled: false, size: 12 });
      expect(dist(p, parent)).toBeGreaterThanOrEqual(59.9);
      expect(dist(p, parent)).toBeLessThanOrEqual(90.1);
      const turn = Math.atan2(p.y - parent.y, p.x - parent.x) - out;
      expect(Math.abs((((turn * 180) / Math.PI + 540) % 360) - 180)).toBeLessThanOrEqual(25.1);
    }
  });

  it("is deterministic", () => {
    const first = ["a", "b", "d", "e", "f", "g", "h"].map((id) => node(id));
    const g = graph({ first, suggested: new Set(["a"]), second: [node("x")], via: new Map([["x", ["b"]]]) });
    expect(radialLayout(g)).toEqual(radialLayout(g));
  });

  it("uses the desktop sizes and ring", () => {
    const placed = radialLayout(graph({ first: [node("a"), node("b")] }), DESKTOP);
    expect(at(placed, "c").size).toBe(66);
    expect(Math.hypot(at(placed, "a").x, at(placed, "a").y)).toBeGreaterThanOrEqual(199.9);
  });

  it("leaves no two labelled nodes closer than a tap target, even when crowded", () => {
    const first = Array.from({ length: 12 }, (_, i) => node(`n${i}`));
    const kids = Array.from({ length: 16 }, (_, i) => node(`k${i}`));
    const via = new Map(kids.map((k, i) => [k.id, [`n${i % 3}`]]));
    const placed = radialLayout(graph({ first, more: 4, second: kids, via }), MOBILE);
    const labelled = placed.filter((p) => p.role !== "second");
    for (let i = 0; i < labelled.length; i++) {
      for (let j = i + 1; j < labelled.length; j++) {
        expect(dist(labelled[i]!, labelled[j]!)).toBeGreaterThanOrEqual(43.9);
      }
    }
  });
});

describe("the collision nudge", () => {
  it("parts overlapping nodes and never moves the centre", () => {
    const placed: Placed[] = [
      { id: "c", role: "center", x: 0, y: 0, size: 48, labelled: true, order: 0 },
      { id: "a", role: "first", x: 10, y: 0, size: 30, labelled: true, order: 1 },
      { id: "b", role: "first", x: 10, y: 0, size: 30, labelled: true, order: 2 },
    ];
    const out = nudge(placed);
    expect(at(out, "c")).toMatchObject({ x: 0, y: 0 });
    expect(dist(at(out, "a"), at(out, "b"))).toBeGreaterThanOrEqual(43.9);
    expect(dist(at(out, "a"), at(out, "c"))).toBeGreaterThanOrEqual(43.9);
    expect(placed[1]).toMatchObject({ x: 10, y: 0 }); // the input isn't changed
  });

  it("leaves a calm layout alone", () => {
    const placed: Placed[] = [
      { id: "c", role: "center", x: 0, y: 0, size: 48, labelled: true, order: 0 },
      { id: "a", role: "first", x: 110, y: 0, size: 30, labelled: true, order: 1 },
    ];
    expect(nudge(placed)).toEqual(placed);
  });
});

describe("the ring's slots", () => {
  it("leave 6 o'clock free for the centre's label", () => {
    const deg = ringSlots(5, 1).map((a) => Math.round(((a * 180) / Math.PI + 450) % 360));
    expect(deg).toEqual([0, 60, 120, 240, 300]);
  });

  it("put a lone neighbour at 12 o'clock", () => {
    expect(ringSlots(1, 0).map((a) => Math.round((a * 180) / Math.PI))).toEqual([-90]);
    expect(ringSlots(0, 0)).toEqual([]);
  });
});

describe("Everything: communities and clusters", () => {
  const ids = ["a1", "a2", "a3", "a4", "b1", "b2", "b3", "b4", "lone"];
  const links: [string, string][] = [
    ["a1", "a2"], ["a1", "a3"], ["a2", "a3"], ["a3", "a4"], ["a1", "a4"],
    ["b1", "b2"], ["b1", "b3"], ["b2", "b3"], ["b3", "b4"], ["b2", "b4"],
    ["a4", "b4"],
  ]; // prettier-ignore

  it("finds the two groups, the same way every time, with the unlinked apart", () => {
    const found = communities(ids, links);
    expect(found).toEqual(communities([...ids].reverse(), links));
    const a = new Set(["a1", "a2", "a3", "a4"].map((id) => found.get(id)));
    const b = new Set(["b1", "b2", "b3", "b4"].map((id) => found.get(id)));
    expect(a.size).toBe(1);
    expect(b.size).toBe(1);
    expect([...a][0]).not.toBe([...b][0]);
    expect(found.get("lone")).toBe(UNLINKED);
  });

  it("labels a cluster by its topic, else its most-linked node; small ones go unlabelled", () => {
    const nodes = ids.map((id) => node(id, id === "a2" ? "topic" : "note", `Title ${id}`));
    const found = communities(ids, links);
    const { clusters, placed } = overviewLayout(nodes, links, found);
    const labelOf = (member: string) => clusters.find((c) => c.members.includes(member))!.label;
    expect(labelOf("a1")).toBe("Title a2");
    expect(labelOf("b1")).toMatch(/Title b[234]/);
    expect(labelOf("lone")).toBe("Not linked yet");
    expect(placed).toHaveLength(ids.length);

    const small = overviewLayout([node("x"), node("y")], [["x", "y"]], communities(["x", "y"], [["x", "y"]]));
    expect(small.clusters[0]!.label).toBeNull();
  });

  it("packs clusters without overlap, unlinked last", () => {
    const nodes = ids.map((id) => node(id));
    const { clusters } = overviewLayout(nodes, links, communities(ids, links));
    expect(clusters.at(-1)!.id).toBe(UNLINKED);
    for (let i = 0; i < clusters.length; i++) {
      for (let j = i + 1; j < clusters.length; j++) {
        const [p, q] = [clusters[i]!, clusters[j]!];
        expect(Math.hypot(p.x - q.x, p.y - q.y)).toBeGreaterThanOrEqual(p.r + q.r);
      }
    }
  });

  it("copes with an empty brain", () => {
    expect(overviewLayout([], [], communities([], []))).toEqual({ placed: [], clusters: [] });
  });
});
