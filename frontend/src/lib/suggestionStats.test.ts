import { describe, expect, it } from "vitest";

import type { SyncRow } from "./db";
import { isLiveSuggestion } from "./links";
import { type StatsGroup, type StatsRow, countsLine, groupStats, judgedLine, keepRateLine, pairLabel } from "./suggestionStats";

function row(fields: Partial<StatsRow>): StatsRow {
  return {
    pair_type: "idea-source",
    prompt_name: "link_judge",
    prompt_version: "v1",
    model: "qwen3.5:4b",
    judged: 0,
    related: 0,
    suggested: 0,
    kept: 0,
    dismissed: 0,
    faded: 0,
    waiting: 0,
    removed: 0,
    keep_rate: null,
    ...fields,
  };
}

describe("suggestion stats (P2-11)", () => {
  it("groups by prompt and model, with totals and their keep rate", () => {
    const groups = groupStats([
      row({ judged: 4, related: 3, suggested: 3, kept: 2, dismissed: 1, keep_rate: 2 / 3 }),
      row({ pair_type: "note-note", judged: 5, related: 1, suggested: 1, dismissed: 1, keep_rate: 0 }),
      row({ prompt_version: "v2", judged: 2, related: 2, suggested: 2, waiting: 2 }),
    ]);

    expect(groups.map((g) => g.label)).toEqual(["link_judge v1 · qwen3.5:4b", "link_judge v2 · qwen3.5:4b"]);
    const [v1, v2] = groups as [StatsGroup, StatsGroup];
    expect(v1.rows.map((r) => r.pair_type)).toEqual(["idea-source", "note-note"]);
    expect(v1.total).toMatchObject({ judged: 9, related: 4, suggested: 4, kept: 2, dismissed: 2, keep_rate: 0.5 });
    expect(v2.total.keep_rate).toBeNull();
  });

  it("reads plainly", () => {
    const decided = row({ judged: 1, related: 1, suggested: 5, kept: 3, dismissed: 1, faded: 1, keep_rate: 0.75 });
    expect(pairLabel("idea-source")).toBe("idea ↔ source");
    expect(keepRateLine(decided)).toBe("75% kept");
    expect(keepRateLine(row({}))).toBe("Nothing decided yet");
    expect(countsLine(decided)).toBe("5 suggested · 3 kept · 1 dismissed · 1 faded");
    expect(countsLine(row({}))).toBe("0 suggested");
    expect(countsLine(row({ suggested: 1, removed: 1 }))).toBe("1 suggested · 1 unlinked");
    expect(judgedLine(decided)).toBe("1 pair judged, 1 related");
  });
});

describe("fading suggestions (P2-11)", () => {
  const now = new Date("2026-10-26T12:00:00Z");
  const edge = (fields: Partial<SyncRow>): SyncRow =>
    ({ id: "e", status: "suggested", expires_at: "2026-11-25T12:00:00Z", ...fields }) as SyncRow;

  it("shows a suggestion until it expires, and nothing that isn't one", () => {
    expect(isLiveSuggestion(edge({}), now)).toBe(true);
    expect(isLiveSuggestion(edge({ expires_at: "2026-10-26T11:59:00Z" }), now)).toBe(false);
    expect(isLiveSuggestion(edge({ expires_at: null }), now)).toBe(true);
    expect(isLiveSuggestion(edge({ status: "kept" }), now)).toBe(false);
    expect(isLiveSuggestion(edge({ deleted_at: "2026-10-26T10:00:00Z" }), now)).toBe(false);
  });
});
