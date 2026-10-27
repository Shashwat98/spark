import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it } from "vitest";

import { WELCOME_BACK, cannedLine, noteFor, recordOpen } from "../features/today/companion";
import { cachedNote, refreshNote } from "./companionNote";
import { getDB } from "./db";

const DAY = "2026-10-28";

function laptop(replies: object[]): { fetch: typeof fetch; urls: string[] } {
  const urls: string[] = [];
  const fetchImpl = (async (url: string) => {
    urls.push(url);
    const next = replies.shift();
    if (!next) throw new TypeError("offline");
    return new Response(JSON.stringify(next), { status: 200 });
  }) as unknown as typeof fetch;
  return { fetch: fetchImpl, urls };
}

describe("today's note", () => {
  beforeEach(async () => {
    await getDB().meta.clear();
  });

  it("is the canned line until the laptop has written one", async () => {
    expect(await noteFor(DAY)).toBe(cannedLine(DAY));
  });

  it("is asked for, polled while it's written, then kept for the day", async () => {
    const { fetch, urls } = laptop([
      { status: "queued", job_id: "j", text: null },
      { status: "queued", job_id: "j", text: null },
      { status: "done", job_id: "j", text: "Half an hour of Guitar today." },
    ]);
    await refreshNote(DAY, getDB(), fetch);
    expect(urls).toEqual(["/api/companion/note", "/api/companion/note/j", "/api/companion/note/j"]);
    expect(await noteFor(DAY)).toBe("Half an hour of Guitar today.");
    expect(await cachedNote("2026-10-29")).toBeNull(); // only for its own day
  }, 10_000);

  it("keeps the day's note when the laptop goes away, and has nothing to say otherwise", async () => {
    await refreshNote(DAY, getDB(), laptop([{ status: "done", text: "A calm morning with Mood." }]).fetch);
    await refreshNote(DAY, getDB(), laptop([]).fetch); // offline
    expect(await noteFor(DAY)).toBe("A calm morning with Mood.");
    await getDB().meta.clear();
    await refreshNote(DAY, getDB(), laptop([{ status: "none", text: null }]).fetch);
    expect(await noteFor(DAY)).toBe(cannedLine(DAY));
  });

  it("gives way to welcome back after 3+ days away", async () => {
    await refreshNote(DAY, getDB(), laptop([{ status: "done", text: "A calm morning with Mood." }]).fetch);
    await recordOpen("2026-10-20");
    await recordOpen(DAY);
    expect(await noteFor(DAY)).toBe(WELCOME_BACK);
  });
});
