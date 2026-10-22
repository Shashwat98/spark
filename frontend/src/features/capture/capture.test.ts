import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { getDB } from "../../lib/db";
import { occursOn } from "../../lib/recurrence";
import { opensCapture } from "./openers";
import { deriveTitle, linkMetadata, normaliseUrl, prefillFromShare } from "./rules";
import { canSave, repeatRule, rowFor, saveCapture, startDay } from "./save";
import { type CaptureDraft, blankDraft, initialDraft, rememberType, saveDraft } from "./store";

const THU = "2026-10-22";
const draft = (patch: Partial<CaptureDraft>): CaptureDraft => ({ ...blankDraft(), ...patch });

beforeEach(async () => {
  const db = getDB();
  await db.open();
  await Promise.all(db.tables.map((table) => table.clear()));
});

// ---------------------------------------------------------------- rules (mirror nodes.py)

describe("titles and links (nodes.py, D-043)", () => {
  it("the title is the first line, without a heading mark, shortened at 120", () => {
    expect(deriveTitle("\n# Dark matter halos\nand more", null)).toBe("Dark matter halos");
    const long = deriveTitle("x".repeat(200), null);
    expect([long.length, long.endsWith("…")]).toEqual([120, true]);
    expect(deriveTitle(null, "https://example.org/a")).toBe("https://example.org/a");
  });

  // The same URLs as backend/tests/test_nodes.py.
  it.each([
    ["https://www.youtube.com/watch?v=abc", { kind: "video" }],
    ["https://youtu.be/abc", { kind: "video" }],
    ["https://arxiv.org/abs/2410.12345v2", { kind: "paper", arxiv_id: "2410.12345" }],
    ["https://arxiv.org/pdf/2410.12345", { kind: "paper", arxiv_id: "2410.12345" }],
    ["https://arxiv.org/list/astro-ph/new", { kind: "paper" }],
    ["https://example.org/paper.PDF", { kind: "pdf" }],
    ["http://example.org/post", { kind: "web" }],
  ])("%s is %o", (url, kind) => {
    expect(linkMetadata(url)).toEqual(kind);
  });

  it.each([
    ["https://example.org/a", "https://example.org/a"],
    ["  example.org/a ", "https://example.org/a"],
    ["arxiv.org/abs/2410.12345", "https://arxiv.org/abs/2410.12345"],
    ["ftp://example.org", null],
    ["not a link", null],
    ["hello", null],
    ["", null],
  ])("normalises %j to %j", (text, url) => {
    expect(normaliseUrl(text)).toBe(url);
  });
});

// ---------------------------------------------------------------- share pre-fill (§3.4)

describe("share pre-fill (SCREENS §3.4)", () => {
  it("a YouTube link: Link, its title, from YouTube", () => {
    expect(prefillFromShare({ title: "Orbital mechanics, simply", url: "https://youtu.be/abc" })).toMatchObject({
      type: "link",
      main: "https://youtu.be/abc",
      title: "Orbital mechanics, simply",
      source: "Shared from YouTube",
    });
  });

  it("an arXiv paper: Link, from arxiv.org", () => {
    expect(prefillFromShare({ url: "https://arxiv.org/abs/2410.12345" })).toMatchObject({
      type: "link",
      source: "Shared from arxiv.org",
    });
  });

  it("text with a URL in it (how Chrome on Android shares): the URL is the link, the rest the note", () => {
    expect(
      prefillFromShare({ title: "", text: "Worth reading later https://www.example.org/post?id=1" }),
    ).toMatchObject({ type: "link", main: "https://www.example.org/post?id=1", note: "Worth reading later", source: "Shared from example.org" });
  });

  it("drops a note that only repeats the title", () => {
    expect(prefillFromShare({ title: "A talk", text: "A talk https://youtu.be/x" }).note).toBe("");
  });

  it("plain text becomes a thought", () => {
    expect(prefillFromShare({ title: "Idea", text: "Sails pushed by lasers" })).toMatchObject({
      type: "thought",
      main: "Idea\nSails pushed by lasers",
    });
  });

  it("a PDF opens on PDF, with its name", () => {
    expect(prefillFromShare({ files: [{ name: "paper.pdf", type: "application/pdf", size: 10 }] })).toMatchObject({
      type: "pdf",
      fileName: "paper.pdf",
    });
  });
});

// ---------------------------------------------------------------- what gets saved

describe("saving (SCREENS §3.3, §3.6)", () => {
  it("Save waits for the required field; PDF can't be saved in Phase 1", () => {
    expect(canSave(draft({ type: "thought", main: "  " }))).toBe(false);
    expect(canSave(draft({ type: "thought", main: "Sails" }))).toBe(true);
    expect(canSave(draft({ type: "link", main: "not a link" }))).toBe(false);
    expect(canSave(draft({ type: "link", main: "example.org" }))).toBe(true);
    expect(canSave(draft({ type: "pdf", main: "x" }))).toBe(false);
  });

  it("a thought is an unprocessed idea (default) or note, titled from its first line (D-022, D-032)", () => {
    expect(rowFor(draft({ main: "Sails\npushed by light" }))).toEqual({
      table: "nodes",
      fields: expect.objectContaining({ type: "idea", title: "Sails", body: "Sails\npushed by light", source_url: null, metadata: { processed: false } }),
    });
    expect(rowFor(draft({ main: "x", thoughtKind: "note" })).fields.type).toBe("note");
  });

  it("a link is a source node with its shared title, note and kind", () => {
    const row = rowFor(draft({ type: "link", main: "youtu.be/abc", title: "A talk", note: " watch later " }));
    expect(row.fields).toMatchObject({
      type: "source",
      title: "A talk",
      body: "watch later",
      source_url: "https://youtu.be/abc",
      metadata: { processed: false, kind: "video" },
    });
    expect(rowFor(draft({ type: "link", main: "https://example.org/a" })).fields.title).toBe("https://example.org/a");
  });

  it("a quick log can name a tracker (D-028)", () => {
    expect(rowFor(draft({ type: "quick_log", main: "Ran 5k", trackerId: "t1" })).fields).toMatchObject({
      kind: "quick_log",
      value_text: "Ran 5k",
      payload: { tracker_id: "t1" },
    });
    expect(rowFor(draft({ type: "quick_log", main: "Ran" })).fields.payload).toEqual({});
  });

  it("a task with no repeat days is one-off, due on its start day", () => {
    expect(rowFor(draft({ type: "task", main: "Call the bank", starts: "tomorrow" }), THU).fields).toMatchObject({
      due_date: "2026-10-23",
      starts_on: null,
      rrule: null,
    });
    expect(startDay(draft({ starts: "pick", pickDate: "2026-11-02" }), THU)).toBe("2026-11-02");
    expect(startDay(draft({ starts: "today" }), THU)).toBe(THU);
  });

  it("a task with repeat days repeats from its start day, with a rule the laptop accepts (D-029)", () => {
    const row = rowFor(draft({ type: "task", main: "Practice scales", repeatDays: [5, 1, 3] }), THU);
    expect(row.fields).toMatchObject({ due_date: null, starts_on: THU, rrule: "FREQ=WEEKLY;BYDAY=MO,WE,FR" });
    expect(occursOn(row.fields as never, "2026-10-23")).toBe(true);
    expect(occursOn(row.fields as never, THU)).toBe(false);
    expect(repeatRule([1, 2, 3, 4, 5, 6, 7])).toBe("FREQ=DAILY");
    expect(repeatRule([])).toBeNull();
  });

  it("saves locally with an outbox entry, and Undo tombstones it", async () => {
    const undo = await saveCapture(draft({ main: "Sails" }));
    const [node] = await getDB().nodes.toArray();
    expect(node).toMatchObject({ type: "idea", title: "Sails", deleted_at: null });
    expect(await getDB().outbox.count()).toBe(1);
    await undo();
    expect((await getDB().nodes.get(node!.id))?.deleted_at).not.toBeNull();
  });
});

// ---------------------------------------------------------------- drafts and openers

describe("drafts and the last-used type (SCREENS §3.1, §3.6)", () => {
  it("opens on the asked type when there's no draft", async () => {
    expect(await initialDraft({ type: "task" })).toMatchObject({ draft: { type: "task" }, restored: false });
  });

  it("a waiting draft comes back as it was, marked restored", async () => {
    await saveDraft(draft({ type: "link", main: "example.org", note: "later" }));
    expect(await initialDraft({ type: "thought" })).toMatchObject({
      draft: { type: "link", main: "example.org", note: "later" },
      restored: true,
    });
  });

  it("an empty draft doesn't count", async () => {
    await saveDraft(draft({ type: "task", main: "  " }));
    expect((await initialDraft({ type: "thought" })).restored).toBe(false);
  });

  it("long press opens the last-used type", async () => {
    expect((await initialDraft({ lastUsed: true })).draft.type).toBe("thought");
    await rememberType("quick_log");
    expect((await initialDraft({ lastUsed: true })).draft.type).toBe("quick_log");
  });

  it("a share wins over a draft", async () => {
    await saveDraft(draft({ main: "old" }));
    const shared = prefillFromShare({ url: "https://youtu.be/abc" });
    expect(await initialDraft({ prefill: shared })).toMatchObject({ draft: { type: "link", source: "Shared from YouTube" }, restored: false });
  });
});

describe("shortcuts (D-036)", () => {
  const key = (k: string, extra: Partial<KeyboardEvent> = {}) =>
    ({ key: k, metaKey: false, ctrlKey: false, altKey: false, shiftKey: false, repeat: false, target: null, ...extra }) as KeyboardEvent;

  it("plain N and Cmd/Ctrl + N open capture", () => {
    expect(opensCapture(key("n"))).toBe(true);
    expect(opensCapture(key("N", { ctrlKey: true }))).toBe(true);
    expect(opensCapture(key("n", { metaKey: true }))).toBe(true);
  });

  it("not other keys, not Alt, not Shift + N, not a held key", () => {
    expect(opensCapture(key("m"))).toBe(false);
    expect(opensCapture(key("n", { altKey: true }))).toBe(false);
    expect(opensCapture(key("N", { shiftKey: true }))).toBe(false);
    expect(opensCapture(key("n", { repeat: true }))).toBe(false);
  });

  it("plain N never fires while typing in a field; Cmd/Ctrl + N still does", () => {
    const field = { closest: (selector: string) => (selector.includes("input") ? {} : null) } as unknown as EventTarget;
    const page = { closest: () => null } as unknown as EventTarget;
    expect(opensCapture(key("n", { target: field }))).toBe(false);
    expect(opensCapture(key("n", { target: page }))).toBe(true);
    expect(opensCapture(key("n", { target: field, ctrlKey: true }))).toBe(true);
  });
});
