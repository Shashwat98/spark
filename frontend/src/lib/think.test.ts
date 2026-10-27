import "fake-indexeddb/auto";

import { beforeEach, describe, expect, it, vi } from "vitest";

import { saveTurn } from "../features/journal/actions";
import { getDB } from "./db";
import { createEntry } from "./journal";
import { askNext, hasThinking, lastLine, offerPause, thinkingHeading, withTurn } from "./think";

const AT = new Date(2026, 9, 27, 21, 40);

describe("the Thinking section", () => {
  it("starts with the session's heading, then questions in italics and answers plain", () => {
    const once = withTurn("Rain all evening.\n", "What made it feel heavy?", " The walk home. ", AT);
    expect(once).toBe("Rain all evening.\n\n## Thinking · 21:40\n\n*What made it feel heavy?*\n\nThe walk home.\n");
    const twice = withTurn(once, "And after?", "Tea.", null);
    expect(twice).toBe(`${once.trimEnd()}\n\n*And after?*\n\nTea.\n`);
    expect(hasThinking(twice)).toBe(true);
    expect(hasThinking("## Thinking about sails")).toBe(false);
  });

  it("keeps a question's own stars from breaking the italics", () => {
    expect(withTurn("", "Was it *really* fine?", "Yes.", null)).toBe("*Was it \\*really\\* fine?*\n\nYes.\n");
    expect(thinkingHeading(AT)).toBe("## Thinking · 21:40");
  });
});

describe("the session", () => {
  it("quotes the last line written, without its Markdown", () => {
    expect(lastLine("First.\n\n- the field has to change fast\n")).toBe("the field has to change fast");
    expect(lastLine("## Thinking · 21:40\n\n*Why?*")).toBe("Why?");
    expect(lastLine("")).toBe("");
  });

  it("offers to pause after every five questions", () => {
    expect([0, 1, 4, 5, 6, 10].map(offerPause)).toEqual([false, false, false, true, false, true]);
  });

  it("asks with the entry and the answered turns", async () => {
    const fetchSpy = vi.fn(async () => new Response(JSON.stringify({ job_id: "j", status: "queued" }), { status: 202 }));
    vi.stubGlobal("fetch", fetchSpy);
    await askNext("e1", "Rain.", [{ question: "Why?", answer: "" }]);
    const [url, init] = fetchSpy.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/journal/think");
    expect(JSON.parse(String(init.body))).toEqual({
      entry_id: "e1",
      entry: "Rain.",
      turns: [{ question: "Why?", answer: "" }],
    });
    vi.unstubAllGlobals();
  });
});

describe("answers are written into the entry on the device", () => {
  beforeEach(async () => {
    const db = getDB();
    await Promise.all([db.nodes.clear(), db.outbox.clear()]);
  });

  it("as each one is sent, read fresh, and queued to sync", async () => {
    const entry = await createEntry(AT);
    await getDB().nodes.update(entry.id, { body: "Rain all evening." });
    await saveTurn(entry.id, "What made it feel heavy?", "The walk home.", AT);
    await saveTurn(entry.id, "And after?", "Tea.", null);
    const stored = (await getDB().nodes.get(entry.id))!;
    expect(stored.body).toBe(
      "Rain all evening.\n\n## Thinking · 21:40\n\n*What made it feel heavy?*\n\nThe walk home.\n\n*And after?*\n\nTea.\n",
    );
    expect(stored.private).toBe(true);
    expect(await getDB().outbox.count()).toBeGreaterThan(0);
  });
});
