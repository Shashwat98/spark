/**
 * The journal (P2-17, SCREENS §9.1–9.2, D-083): entries are `journal_entry` nodes, private
 * by default, written on the device first like every other capture, so the journal works
 * offline. Their titles come from when they were started ("Evening, 14 Oct"); the list
 * groups them by week.
 */

import { type SparkDB, type SyncRow, getDB } from "./db";
import { create } from "./repo";

const dayMonth = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });
const weekdayDate = new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short" });
const clock = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit" });
const monthName = new Intl.DateTimeFormat("en-GB", { month: "long" });
const monthYear = new Intl.DateTimeFormat("en-GB", { month: "long", year: "numeric" });

/** "Morning", "Afternoon", "Evening" or "Night", by the hour it was started. */
export function partOfDay(date: Date): string {
  const h = date.getHours();
  if (h >= 5 && h < 12) return "Morning";
  if (h >= 12 && h < 17) return "Afternoon";
  if (h >= 17 && h < 22) return "Evening";
  return "Night";
}

/** "Evening, 14 Oct" (the owner's choice: titles from the date). */
export function journalTitle(date: Date): string {
  return `${partOfDay(date)}, ${dayMonth.format(date)}`;
}

/**
 * "Tue 14 Oct · 21:40", the list's caption and the editor's top line; "Tue 14 Oct" without a
 * time, and "Thu 14 Mar 2024" in another year (imported entries, D-084).
 */
export function entryWhen(iso: string, withTime = true, now: Date = new Date()): string {
  const date = new Date(iso);
  const year = date.getFullYear() === now.getFullYear() ? "" : ` ${date.getFullYear()}`;
  const day = weekdayDate.format(date).replace(",", "") + year;
  return withTime ? `${day} · ${clock.format(date)}` : day;
}

/** An entry's when: an imported one dated by its day alone has no time to show (D-084). */
export function whenOf(entry: SyncRow, now: Date = new Date()): string {
  const imported = (entry.metadata as Record<string, unknown> | null | undefined)?.imported as
    | { time?: unknown }
    | undefined;
  return entryWhen(entry.created_at, imported?.time !== false, now);
}

/** Monday 00:00 of the date's week, local time. */
function weekStart(date: Date): number {
  const d = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  return d.getTime();
}

/** "This week", "Last week", then month names ("October", or "October 2025" in another year). */
export function weekGroup(iso: string, now: Date = new Date()): string {
  const date = new Date(iso);
  const thisWeek = weekStart(now);
  const start = weekStart(date);
  if (start >= thisWeek) return "This week";
  if (start >= thisWeek - 7 * 86_400_000) return "Last week";
  return date.getFullYear() === now.getFullYear() ? monthName.format(date) : monthYear.format(date);
}

export interface EntryGroup {
  heading: string;
  entries: SyncRow[];
}

/** Live entries, newest first, grouped by week then month (SCREENS §9.1). */
export function groupEntries(nodes: SyncRow[], now: Date = new Date()): EntryGroup[] {
  const entries = nodes
    .filter((n) => n.type === "journal_entry" && !n.deleted_at && n.status !== "archived")
    .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
  const groups: EntryGroup[] = [];
  for (const entry of entries) {
    const heading = weekGroup(entry.created_at, now);
    const last = groups.at(-1);
    if (last?.heading === heading) last.entries.push(entry);
    else groups.push({ heading, entries: [entry] });
  }
  return groups;
}

export function wordCount(text: string): number {
  return text.trim() ? text.trim().split(/\s+/).length : 0;
}

/** "1 word", "212 words". */
export function wordsLabel(text: string): string {
  const n = wordCount(text);
  return `${n} ${n === 1 ? "word" : "words"}`;
}

/** The first two lines of an entry, for its row in the list. */
export function preview(body: unknown): string {
  return String(body ?? "")
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)
    .slice(0, 2)
    .join(" ");
}

/**
 * Enter inside a list item continues the list ("- ", "* ", "3. " → "4. "); Enter on an
 * empty item ends it. Returns the new text and caret, or null when Enter is just Enter.
 */
export function continueList(body: string, caret: number): { body: string; caret: number } | null {
  const start = body.lastIndexOf("\n", caret - 1) + 1;
  const line = body.slice(start, caret);
  const m = /^(\s*)([-*]|(\d+)\.) (.*)$/.exec(line);
  if (!m) return null;
  const [, indent, bullet, number, rest] = m;
  if (!rest!.trim()) {
    // An empty item: the list ends here.
    return { body: body.slice(0, start) + body.slice(caret), caret: start };
  }
  const marker = number ? `${Number(number) + 1}.` : bullet;
  const insert = `\n${indent}${marker} `;
  return { body: body.slice(0, caret) + insert + body.slice(caret), caret: caret + insert.length };
}

/** A new, empty entry, private by default (D-083); titled by when it's started. */
export async function createEntry(now: Date = new Date(), db: SparkDB = getDB()): Promise<SyncRow> {
  return create(
    "nodes",
    {
      type: "journal_entry",
      title: journalTitle(now),
      body: null,
      area_id: null,
      private: true,
      source_url: null,
      status: "active",
      metadata: { processed: false },
    },
    db,
  );
}

// ---------------------------------------------------------------- always dark in Journal

const JOURNAL_DARK = "spark.journalDark";

/** "Always dark in Journal": on by default, per device (D-030, D-066). */
export function journalDark(): boolean {
  try {
    return localStorage.getItem(JOURNAL_DARK) !== "off";
  } catch {
    return true;
  }
}

export function setJournalDark(on: boolean): void {
  try {
    localStorage.setItem(JOURNAL_DARK, on ? "on" : "off");
  } catch {
    // not remembered; it's on for this visit's default
  }
}

/** Is this path part of the Journal tab? */
export function inJournal(pathname: string): boolean {
  return pathname === "/journal" || pathname.startsWith("/journal/");
}
