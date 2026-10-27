import "fake-indexeddb/auto";

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { saveBody } from "../features/note/actions";
import { type SyncRow, getDB } from "./db";
import {
  continueList,
  createEntry,
  entryWhen,
  groupEntries,
  inJournal,
  journalDark,
  journalTitle,
  preview,
  setJournalDark,
  weekGroup,
  whenOf,
  wordsLabel,
} from "./journal";
import { applyTheme, forceTheme } from "./theme";

// Monday 27 Oct 2026, 21:00 local time.
const NOW = new Date(2026, 9, 27, 21, 0);
const local = (y: number, m: number, d: number, h = 12) => new Date(y, m - 1, d, h).toISOString();

describe("journal titles and times", () => {
  it("come from when the entry was started", () => {
    expect(journalTitle(new Date(2026, 9, 14, 21, 40))).toBe("Evening, 14 Oct");
    expect(journalTitle(new Date(2026, 9, 14, 7))).toBe("Morning, 14 Oct");
    expect(journalTitle(new Date(2026, 9, 14, 14))).toBe("Afternoon, 14 Oct");
    expect(journalTitle(new Date(2026, 9, 14, 1))).toBe("Night, 14 Oct");
    expect(entryWhen(new Date(2026, 9, 14, 21, 40).toISOString(), true, NOW)).toBe("Wed 14 Oct · 21:40");
  });

  it("leave out the time of an imported entry dated by its day alone", () => {
    const created_at = new Date(2024, 2, 14, 12).toISOString();
    const entry = (metadata: unknown) => ({ id: "e", created_at, metadata }) as unknown as SyncRow;
    expect(whenOf(entry({ imported: { time: false } }), new Date(2024, 9, 1))).toBe("Thu 14 Mar");
    expect(whenOf(entry({ imported: { time: false } }), NOW)).toBe("Thu 14 Mar 2024");
    expect(whenOf(entry({ imported: { time: true } }), NOW)).toBe("Thu 14 Mar 2024 · 12:00");
    expect(whenOf(entry({ processed: true }), new Date(2024, 9, 1))).toBe("Thu 14 Mar · 12:00");
  });
});

describe("the list's groups", () => {
  it("are This week, Last week, then months (with the year when it's another year)", () => {
    expect(weekGroup(local(2026, 10, 27), NOW)).toBe("This week");
    expect(weekGroup(local(2026, 10, 26, 0), NOW)).toBe("This week"); // Monday counts
    expect(weekGroup(local(2026, 10, 25), NOW)).toBe("Last week");
    expect(weekGroup(local(2026, 10, 19), NOW)).toBe("Last week");
    expect(weekGroup(local(2026, 10, 18), NOW)).toBe("October");
    expect(weekGroup(local(2025, 12, 3), NOW)).toBe("December 2025");
  });

  it("hold live entries only, newest first", () => {
    const entry = (id: string, created: string, patch: Partial<SyncRow> = {}) =>
      ({ id, type: "journal_entry", created_at: created, deleted_at: null, status: "active", ...patch }) as SyncRow;
    const groups = groupEntries(
      [
        entry("a", local(2026, 10, 20)),
        entry("b", local(2026, 10, 27)),
        entry("c", local(2026, 10, 26)),
        entry("gone", local(2026, 10, 27), { deleted_at: local(2026, 10, 27) }),
        { ...entry("note", local(2026, 10, 27)), type: "note" },
        entry("d", local(2026, 9, 2)),
      ],
      NOW,
    );
    expect(groups.map((g) => [g.heading, g.entries.map((e) => e.id)])).toEqual([
      ["This week", ["b", "c"]],
      ["Last week", ["a"]],
      ["September", ["d"]],
    ]);
  });
});

describe("words and previews", () => {
  it("count words and show the first two lines", () => {
    expect(wordsLabel("")).toBe("0 words");
    expect(wordsLabel("  one ")).toBe("1 word");
    expect(wordsLabel("Spent the evening\nreading again")).toBe("5 words");
    expect(preview("\nFirst line\n\nSecond line\nThird")).toBe("First line Second line");
  });
});

describe("list shortcuts", () => {
  it("continue a bullet or numbered list", () => {
    expect(continueList("- milk", 6)).toEqual({ body: "- milk\n- ", caret: 9 });
    expect(continueList("  * eggs", 8)).toEqual({ body: "  * eggs\n  * ", caret: 13 });
    expect(continueList("intro\n3. third", 14)).toEqual({ body: "intro\n3. third\n4. ", caret: 18 });
  });

  it("end the list on an empty item, and leave plain lines alone", () => {
    expect(continueList("- milk\n- ", 9)).toEqual({ body: "- milk\n", caret: 7 });
    expect(continueList("just a line", 11)).toBeNull();
    expect(continueList("-no space", 9)).toBeNull();
  });
});

describe("always dark in Journal", () => {
  // Node has no DOM: just enough of one for the theme.
  beforeEach(() => {
    const store = new Map<string, string>();
    vi.stubGlobal("localStorage", {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
      removeItem: (k: string) => void store.delete(k),
      clear: () => store.clear(),
    });
    vi.stubGlobal("document", { documentElement: { dataset: {} }, querySelectorAll: () => [] });
    vi.stubGlobal("getComputedStyle", () => ({ getPropertyValue: () => "" }));
  });
  afterEach(() => vi.unstubAllGlobals());

  it("is on by default and remembered per device", () => {
    localStorage.clear();
    expect(journalDark()).toBe(true);
    setJournalDark(false);
    expect(journalDark()).toBe(false);
    setJournalDark(true);
    expect(journalDark()).toBe(true);
  });

  it("forces dark over a light choice, then hands back", () => {
    localStorage.setItem("spark.theme", "light");
    applyTheme();
    expect(document.documentElement.dataset.theme).toBe("light");
    forceTheme("dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(applyTheme()).toBe("dark"); // a system change while forced keeps it dark
    forceTheme(null);
    expect(document.documentElement.dataset.theme).toBe("light");
  });

  it("covers the Journal tab only", () => {
    expect(inJournal("/journal")).toBe(true);
    expect(inJournal("/journal/abc")).toBe(true);
    expect(inJournal("/journalling")).toBe(false);
    expect(inJournal("/brain")).toBe(false);
  });
});

describe("writing offline", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.nodes.clear(), db.outbox.clear()]);
  });

  it("makes a private entry titled by the date, saved on the device and queued to sync", async () => {
    const entry = await createEntry(new Date(2026, 9, 14, 21, 40));
    await saveBody(entry.id, "Spent the evening reading about plasma propulsion again.");
    const stored = (await getDB().nodes.get(entry.id))!;
    expect(stored).toMatchObject({ type: "journal_entry", title: "Evening, 14 Oct", private: true });
    expect(stored.body).toBe("Spent the evening reading about plasma propulsion again.");
    expect(await getDB().outbox.count()).toBeGreaterThan(0);
  });
});
