import "fake-indexeddb/auto";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { createNoteTitled, deleteNode, saveBody, undeleteNode } from "../features/note/actions";
import { SparkDB, type SyncRow } from "./db";
import {
  bodyWithoutTitle,
  completionAt,
  insertCompletion,
  linkedGroups,
  metaCaption,
  sourceLine,
  suggestionsFor,
  titleMap,
} from "./notes";
import { create } from "./repo";
import { newFormRequested, requestNewResearchForm } from "./researchForm";
import { withWikilinkHrefs } from "./wikilinks";

function node(id: string, fields: Partial<SyncRow> = {}): SyncRow {
  return {
    id,
    type: "note",
    title: id,
    status: "active",
    created_at: "2026-10-12T10:00:00Z",
    updated_at: "2026-10-12T10:00:00Z",
    deleted_at: null,
    ...fields,
  } as SyncRow;
}

function edge(id: string, src: string, dst: string, fields: Partial<SyncRow> = {}): SyncRow {
  return {
    id,
    src,
    dst,
    type: "relates_to",
    status: "manual",
    created_at: "2026-10-12T10:00:00Z",
    updated_at: "2026-10-12T10:00:00Z",
    deleted_at: null,
    ...fields,
  } as SyncRow;
}

describe("what the note page shows (P2-14)", () => {
  const nodes = new Map(
    [
      node("me", { type: "idea" }),
      node("paper", { type: "source", title: "Attention" }),
      node("sails", { title: "Sails" }),
      node("mentioner", { title: "Mentioner" }),
      node("gone", { deleted_at: "2026-10-20T00:00:00Z" }),
      node("radar", { type: "source", status: "suggested" }),
      node("night", { type: "journal_entry", title: "Tuesday" }),
    ].map((n) => [n.id, n]),
  );

  it("groups everything linked both ways, and says how", () => {
    const groups = linkedGroups(
      "me",
      [
        edge("e1", "me", "paper", { status: "kept" }),
        edge("e2", "me", "sails", { type: "mentions" }),
        edge("e3", "mentioner", "me", { type: "mentions" }),
        edge("e4", "night", "me"),
        edge("e5", "me", "gone"),
        edge("e6", "me", "radar", { status: "suggested" }),
        edge("e7", "me", "sails", { deleted_at: "2026-10-20T00:00:00Z" }),
        edge("e8", "sails", "me"), // a hand link too: the mention row says more
      ],
      nodes,
    );
    expect(groups.map((g) => [g.heading, g.rows.map((r) => [r.other.id, r.how, r.canUnlink])])).toEqual([
      ["Sources", [["paper", null, true]]],
      [
        "Notes",
        [
          ["mentioner", "mentions this", false],
          ["sails", "mentioned in the text", false],
        ],
      ],
      ["Journal", [["night", null, true]]],
    ]);
  });

  it("suggests only live links to notes already in the brain, best first", () => {
    const now = new Date("2026-10-26T00:00:00Z");
    const found = suggestionsFor(
      "me",
      [
        edge("weak", "me", "sails", { status: "suggested", score: 0.6, expires_at: "2026-11-20T00:00:00Z" }),
        edge("strong", "paper", "me", { status: "suggested", score: 0.9, expires_at: "2026-11-20T00:00:00Z" }),
        edge("faded", "me", "mentioner", { status: "suggested", score: 1, expires_at: "2026-10-25T00:00:00Z" }),
        edge("match", "radar", "me", { status: "suggested", score: 1, expires_at: "2026-11-20T00:00:00Z" }),
        edge("kept", "me", "night", { status: "kept", score: 1 }),
      ],
      nodes,
      now,
    );
    expect(found.map((s) => s.edge.id)).toEqual(["strong", "weak"]);
  });

  it("captions a node and a source", () => {
    expect(metaCaption(node("x", { type: "idea" }), "Learning")).toBe("Idea · Learning · added 12 Oct");
    expect(metaCaption(node("x"), null)).toBe("Note · added 12 Oct");
    const paper = node("p", {
      type: "source",
      metadata: { site: "arXiv", year: 2017, authors: ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar"] },
    });
    expect(sourceLine(paper)).toBe("arXiv · 2017 · Ashish Vaswani, Noam Shazeer et al.");
    expect(sourceLine(node("q"))).toBeNull();
  });

  it("resolves a title to the oldest live page, never itself or a radar paper", () => {
    const rows = [
      node("new", { title: "Sails", created_at: "2026-10-20T00:00:00Z" }),
      node("old", { title: "sails ", created_at: "2026-10-01T00:00:00Z" }),
      node("radar", { title: "Paper", status: "suggested" }),
      node("me", { title: "Me" }),
    ];
    const map = titleMap(rows, "me");
    expect(map.get("sails")).toBe("old");
    expect(map.has("paper")).toBe(false);
    expect(map.has("me")).toBe(false);
  });
});

describe("[[ autocomplete in edit mode (SCREENS §6.4)", () => {
  const titles = ["Solar sails", "Ion thrusters", "Sails of light", "Sourdough", "solar SAILS"];

  it("lists matching titles while a link is open, prefix matches first, at most 6", () => {
    const body = "See [[sai";
    expect(completionAt(body, body.length, titles)).toEqual({
      start: 6,
      query: "sai",
      matches: ["Sails of light", "Solar sails"],
    });
    expect(completionAt("See [[Sails]] and", 17, titles)).toBeNull();
    expect(completionAt("No link here", 12, titles)).toBeNull();
    const many = Array.from({ length: 10 }, (_, i) => `Note ${i}`);
    expect(completionAt("[[note", 6, many)?.matches).toHaveLength(6);
  });

  it("puts the chosen title in and closes the link once", () => {
    const body = "See [[sai";
    const c = completionAt(body, body.length, titles)!;
    expect(insertCompletion(body, c, body.length, "Solar sails")).toEqual({
      body: "See [[Solar sails]]",
      caret: 19,
    });
    const closed = "See [[sa]] too";
    const c2 = completionAt(closed, 8, titles)!;
    expect(insertCompletion(closed, c2, 8, "Sourdough").body).toBe("See [[Sourdough]] too");
  });
});

describe("rendering wikilinks (SCREENS §6.3)", () => {
  it("turns links into renderer links, leaving code alone", () => {
    const body = "A [[Solar sails]], [[Ion drives|the drive]] and [[Sails#Materials]].\n\n`[[not this]]`\n\n```\n[[nor this]]\n```";
    expect(withWikilinkHrefs(body)).toBe(
      "A [Solar sails](wikilink:Solar%20sails), [the drive](wikilink:Ion%20drives) and [Sails](wikilink:Sails)." +
        "\n\n`[[not this]]`\n\n```\n[[nor this]]\n```",
    );
  });
});

let db: SparkDB;
let n = 0;

beforeEach(async () => {
  db = new SparkDB(`note-page-${++n}`);
  await db.open();
});

afterEach(async () => {
  db.close();
  await db.delete();
});

describe("saving from the page, offline", () => {
  it("saves the body, derives its mentions, and marks it to be read again", async () => {
    const sails = await create("nodes", { type: "note", title: "Sails", status: "active", metadata: {} }, db);
    const me = await create(
      "nodes",
      { type: "idea", title: "Me", body: "First", status: "active", metadata: { processed: true } },
      db,
    );

    await saveBody(me.id, "Now about [[Sails]].", db);

    const saved = await db.nodes.get(me.id);
    expect(saved?.body).toBe("Now about [[Sails]].");
    expect((saved?.metadata as Record<string, unknown>).processed).toBe(false);
    const mentions = (await db.edges.toArray()).filter((e) => e.type === "mentions" && !e.deleted_at);
    expect(mentions.map((e) => [e.src, e.dst])).toEqual([[me.id, sails.id]]);
  });

  it("an unresolved link's note is made, and the link resolves to it", async () => {
    const me = await create("nodes", { type: "note", title: "Me", body: "See [[Later]]", status: "active", metadata: {} }, db);
    await saveBody(me.id, "See [[Later]] now", db);
    expect((await db.edges.toArray()).filter((e) => !e.deleted_at)).toEqual([]);

    const later = await createNoteTitled("Later", db);

    expect(later).toMatchObject({ type: "note", title: "Later", body: null, status: "active" });
    const mentions = (await db.edges.toArray()).filter((e) => e.type === "mentions" && !e.deleted_at);
    expect(mentions.map((e) => [e.src, e.dst])).toEqual([[me.id, later.id]]);
  });

  it("delete is a tombstone that Undo brings back", async () => {
    const me = await create("nodes", { type: "note", title: "Me", status: "active", metadata: {} }, db);
    await deleteNode(me.id, db);
    expect((await db.nodes.get(me.id))?.deleted_at).toBeTruthy();
    await undeleteNode(me.id, db);
    expect((await db.nodes.get(me.id))?.deleted_at).toBeNull();
  });

  it("Regenerate is a flag that syncs, and Undo clears it", async () => {
    const idea = await create("nodes", { type: "idea", title: "Sail", status: "active", metadata: { processed: true } }, db);
    await requestNewResearchForm(idea.id, true, db);
    expect(newFormRequested(await db.nodes.get(idea.id))).toBe(true);
    await requestNewResearchForm(idea.id, false, db);
    const row = await db.nodes.get(idea.id);
    expect(newFormRequested(row)).toBe(false);
    expect((row?.metadata as Record<string, unknown>).processed).toBe(true);
    const queued = (await db.outbox.toArray()).filter((e) => e.row_id === idea.id);
    expect((queued[0]?.row.metadata as Record<string, unknown>).research_form_requested).toBe(false);
  });
});

describe("bodyWithoutTitle", () => {
  it("leaves out a first line that only repeats the title, and the blank lines after it", () => {
    expect(bodyWithoutTitle("Sail plus ion drive\n\nA sail carries a thruster.", "Sail plus ion drive")).toBe(
      "A sail carries a thruster.",
    );
    expect(bodyWithoutTitle("\n# Sail plus ion drive\nA sail.", "sail plus  ion drive")).toBe("A sail.");
  });

  it("keeps the body when its first line says more than the title", () => {
    const body = "Sail plus ion drive, near the Sun\n\nA sail.";
    expect(bodyWithoutTitle(body, "Sail plus ion drive")).toBe(body);
    expect(bodyWithoutTitle("A long first line…", "A long first…")).toBe("A long first line…");
  });

  it("keeps the body without a title", () => {
    expect(bodyWithoutTitle("Just text", null)).toBe("Just text");
    expect(bodyWithoutTitle("", "Title")).toBe("");
  });

  it("leaves nothing when the body is only its title", () => {
    expect(bodyWithoutTitle("Magnetic sail\n", "Magnetic sail")).toBe("");
  });
});
