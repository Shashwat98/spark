import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { getDB } from "../../lib/db";
import { occursOn } from "../../lib/recurrence";
import { opensCapture } from "./openers";
import { deriveTitle, linkMetadata, normaliseUrl, prefillFromShare } from "./rules";
import { canSave, repeatRule, rowFor, saveCapture, startDay } from "./save";
import { type CaptureDraft, blankDraft, initialDraft, loadDraftFile, rememberType, saveDraft, stageFile } from "./store";
import { MAX_FILE_BYTES, sha256Hex } from "../../lib/files";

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

  it("a PDF opens on PDF, titled from its name", () => {
    expect(prefillFromShare({ files: [{ name: "Solar sails.pdf", type: "application/pdf", size: 10 }] })).toMatchObject({
      type: "pdf",
      title: "Solar sails",
      fileName: "Solar sails.pdf",
    });
  });
});

// ---------------------------------------------------------------- what gets saved

describe("saving (SCREENS §3.3, §3.6)", () => {
  it("Save waits for the required field; a PDF needs a file of at most 50 MB", () => {
    expect(canSave(draft({ type: "thought", main: "  " }))).toBe(false);
    expect(canSave(draft({ type: "thought", main: "Sails" }))).toBe(true);
    expect(canSave(draft({ type: "link", main: "not a link" }))).toBe(false);
    expect(canSave(draft({ type: "link", main: "example.org" }))).toBe(true);
    expect(canSave(draft({ type: "pdf", main: "x" }))).toBe(false);
    expect(canSave(draft({ type: "pdf", file: { name: "a.pdf", size: 2048, pages: 3 } }))).toBe(true);
    expect(canSave(draft({ type: "pdf", file: { name: "a.pdf", size: MAX_FILE_BYTES + 1, pages: null } }))).toBe(false);
  });

  it("a paper or a PDF link says whether to keep the PDF; checked unless changed (SCREENS §3.4)", () => {
    const meta = (patch: Partial<CaptureDraft>) => rowFor(draft({ type: "link", ...patch })).fields.metadata;
    expect(meta({ main: "https://arxiv.org/abs/2401.00001" })).toMatchObject({ kind: "paper", save_pdf: true });
    expect(meta({ main: "https://e.org/a.pdf", savePdf: false })).toMatchObject({ kind: "pdf", save_pdf: false });
    expect(meta({ main: "https://e.org/post" })).toEqual({ processed: false, kind: "web" });
    // A page the laptop found to be a PDF: only once the switch was shown and changed.
    expect(meta({ main: "https://e.org/post", savePdf: false })).toMatchObject({ save_pdf: false });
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
    const fields = (time: string) => rowFor(draft({ type: "task", main: "Run", time }), THU).fields;
    expect(fields("").start_time).toBeNull(); // the time is optional (P3-12)
    expect(fields("18:30").start_time).toBe("18:30:00");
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

describe("PDFs (SCREENS §3.3, P2-09)", () => {
  const pdf = () => new Blob(["%PDF-1.7\n1 0 obj << /Type /Page >> endobj\n2 0 obj << /Type /Page >> endobj"], { type: "application/pdf" });

  it("a PDF is a source with no address, its attachment and the kept file; Undo drops all three", async () => {
    const blob = pdf();
    const file = await stageFile(blob, "Solar sails.pdf");
    expect(file).toEqual({ name: "Solar sails.pdf", size: blob.size, pages: 2 });

    const undo = await saveCapture(draft({ type: "pdf", file, note: "For the sails idea" }));

    const db = getDB();
    const [node] = await db.nodes.toArray();
    const [attachment] = await db.attachments.toArray();
    expect(node).toMatchObject({
      type: "source",
      title: "Solar sails",
      body: "For the sails idea",
      source_url: null,
      metadata: { processed: false, kind: "pdf" },
    });
    expect(attachment).toMatchObject({
      node_id: node!.id,
      filename: "Solar sails.pdf",
      mime_type: "application/pdf",
      size_bytes: blob.size,
      sha256: await sha256Hex(blob),
    });
    expect((await db.files.get(attachment!.id))?.name).toBe("Solar sails.pdf");
    expect((await db.outbox.toArray()).map((e) => e.table)).toEqual(["nodes", "attachments"]);

    await undo();
    expect((await db.nodes.get(node!.id))?.deleted_at).not.toBeNull();
    expect((await db.attachments.get(attachment!.id))?.deleted_at).not.toBeNull();
    expect(await db.files.count()).toBe(0);
  });

  it("a closed sheet keeps the file with the draft; saving something else lets it go", async () => {
    const file = await stageFile(pdf(), "a.pdf");
    await saveDraft(draft({ type: "pdf", file }));
    expect((await loadDraftFile())?.name).toBe("a.pdf");
    expect((await initialDraft({})).draft.file).toEqual(file);

    await saveDraft(null);
    expect(await loadDraftFile()).toBeNull();
  });

  it("a file over 50 MB isn't kept", async () => {
    const big = { size: MAX_FILE_BYTES + 1 } as Blob;
    expect(await stageFile(big, "big.pdf")).toEqual({ name: "big.pdf", size: MAX_FILE_BYTES + 1, pages: null });
    expect(await loadDraftFile()).toBeNull();
  });
});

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

describe("a task added from the calendar (P3-14)", () => {
  const slot = { day: THU, time: "18:30" };

  it("starts as a task on that day at that time, and saves so", async () => {
    const { draft: opened, restored } = await initialDraft({ slot });
    expect([opened.type, opened.starts, opened.pickDate, opened.time, restored]).toEqual(["task", "pick", THU, "18:30", false]);
    expect(rowFor({ ...opened, main: "Call home" }).fields).toMatchObject({ due_date: THU, start_time: "18:30:00" });
  });

  it("brings back what was waiting, a task at the new time", async () => {
    await saveDraft(draft({ type: "task", main: "Call home", time: "09:00" }));
    expect((await initialDraft({ slot })).draft).toMatchObject({ main: "Call home", time: "18:30", pickDate: THU });
    await saveDraft(draft({ type: "thought", main: "An idea" }));
    expect((await initialDraft({ slot })).draft).toMatchObject({ type: "thought", main: "An idea" });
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
