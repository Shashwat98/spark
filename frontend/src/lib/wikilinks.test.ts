import "fake-indexeddb/auto";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import cases from "./wikilinks.cases.json";
import { SparkDB, type SyncRow } from "./db";
import { NotASuggestion, MentionsAreText, dismissSuggestion, keepSuggestion, linkNodes, restoreSuggestion, unlink } from "./links";
import { create, update } from "./repo";
import { afterNodeSaved, mentionEdgeId, normaliseTitle, parseWikilinks } from "./wikilinks";

describe("the shared wikilink cases (same as the laptop's, D-072)", () => {
  it.each(cases.parse.map((c) => [String(c.body).slice(0, 30), c] as const))("parses %s", (_, c) => {
    expect(parseWikilinks(c.body)).toEqual(c.links);
  });

  it.each(cases.normalise.map((c) => [c.key, c] as const))("normalises to %s", (_, c) => {
    expect(normaliseTitle(c.title)).toBe(c.key);
  });

  it("gives a mention the same id as the laptop", async () => {
    for (const c of cases.ids) expect(await mentionEdgeId(c.src, c.dst)).toBe(c.id);
  });
});

let db: SparkDB;
let n = 0;

beforeEach(async () => {
  db = new SparkDB(`wikilinks-${++n}`);
  await db.open();
});

afterEach(async () => {
  db.close();
  await db.delete();
});

async function note(title: string, body = title, extra: Record<string, unknown> = {}): Promise<SyncRow> {
  const row = await create("nodes", { type: "note", title, body, status: "active", ...extra }, db);
  await afterNodeSaved(row.id, { created: true }, db);
  return row;
}

async function liveMentions(): Promise<SyncRow[]> {
  return (await db.edges.toArray()).filter((e) => e.type === "mentions" && !e.deleted_at);
}

describe("mentions derived on the device, offline", () => {
  it("a [[link]] to an existing page becomes a queued mention with the laptop's id and time", async () => {
    const sails = await note("Solar sails");
    const idea = await note("Idea", "Push probes with [[solar SAILS]] and [[Lasers]].");

    const [edge] = await liveMentions();
    expect(edge).toMatchObject({
      id: await mentionEdgeId(idea.id, sails.id),
      src: idea.id,
      dst: sails.id,
      status: "manual",
      created_at: idea.updated_at,
      updated_at: idea.updated_at,
    });
    const queued = (await db.outbox.toArray()).filter((e) => e.table === "edges");
    expect(queued.map((e) => e.row_id)).toEqual([edge!.id]);
  });

  it("a page made later picks up the links waiting for it", async () => {
    const idea = await note("Idea", "Push probes with [[Lasers]]");
    expect(await liveMentions()).toEqual([]);

    const lasers = await note("Lasers");

    const [edge] = await liveMentions();
    expect([edge!.src, edge!.dst]).toEqual([idea.id, lasers.id]);
  });

  it("removing the link from the text removes the mention; putting it back restores the same row", async () => {
    await note("Solar sails");
    const idea = await note("Idea", "Uses [[Solar sails]]");
    const [first] = await liveMentions();

    await update("nodes", idea.id, { body: "No links now" }, db);
    await afterNodeSaved(idea.id, { changed: ["body"] }, db);
    expect(await liveMentions()).toEqual([]);

    await update("nodes", idea.id, { body: "Back to [[Solar sails]]" }, db);
    await afterNodeSaved(idea.id, { changed: ["body"] }, db);
    expect((await liveMentions()).map((e) => e.id)).toEqual([first!.id]);
  });

  it("renaming a page unlinks text that used the old title", async () => {
    const sails = await note("Solar sails");
    await note("Idea", "Uses [[Solar sails]]");

    await update("nodes", sails.id, { title: "Light sails" }, db);
    await afterNodeSaved(sails.id, { changed: ["title"] }, db);

    expect(await liveMentions()).toEqual([]);
  });

  it("never links a note to itself, and links to the oldest page with the title", async () => {
    const older = await note("Twins"); // made first, so it's the oldest
    await note("Twins", "Twins");
    const selfish = await note("Twins", "Twins and [[Twins]]");

    const mine = (await liveMentions()).filter((e) => e.src === selfish.id);
    expect(mine.map((e) => e.dst)).toEqual([older.id]);
  });
});

describe("keep, dismiss and link offline", () => {
  async function suggested(): Promise<SyncRow> {
    const a = await note("Idea");
    const b = await note("Paper");
    const edge: SyncRow = {
      id: "0192f3a0-0000-7000-8000-0000000000aa",
      src: a.id,
      dst: b.id,
      type: "relates_to",
      status: "suggested",
      reason: "Both are about light pressure.",
      created_at: "2026-10-20T08:00:00Z",
      updated_at: "2026-10-20T08:00:00Z",
      deleted_at: null,
      origin_device: "laptop",
      server_seq: 7,
    };
    await db.edges.put(edge); // as pulled from the laptop
    return edge;
  }

  it("keep and dismiss are queued like any other change, and Undo puts the suggestion back", async () => {
    const edge = await suggested();

    await keepSuggestion(edge.id, db);
    expect((await db.edges.get(edge.id))?.status).toBe("kept");
    await restoreSuggestion(edge.id, db);
    await dismissSuggestion(edge.id, db);

    const row = await db.edges.get(edge.id);
    expect(row?.status).toBe("dismissed");
    expect(row?.reason).toBe("Both are about light pressure.");
    const queued = (await db.outbox.toArray()).filter((e) => e.table === "edges");
    expect(queued.map((e) => [e.row_id, e.row.status])).toEqual([[edge.id, "dismissed"]]);
  });

  it("only suggestions can be kept or dismissed", async () => {
    const a = await note("A");
    const b = await note("B");
    const manual = await linkNodes(a.id, b.id, "relates_to", db);
    await expect(keepSuggestion(manual.id, db)).rejects.toBeInstanceOf(NotASuggestion);
  });

  it("links by hand and unlinks with a tombstone; mentions are the text's", async () => {
    const a = await note("A");
    const b = await note("B", "See [[A]]");
    const manual = await linkNodes(a.id, b.id, "extends", db);
    expect(manual).toMatchObject({ status: "manual", type: "extends" });

    await unlink(manual.id, db);
    expect((await db.edges.get(manual.id))?.deleted_at).toBeTruthy();

    const [mention] = await liveMentions();
    await expect(unlink(mention!.id, db)).rejects.toBeInstanceOf(MentionsAreText);
    expect(() => linkNodes(a.id, a.id, "relates_to", db)).toThrow("itself");
  });
});
