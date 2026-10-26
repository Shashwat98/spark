/**
 * Suggested links' keep/dismiss stats (P2-11, D-077), for Settings' "Suggestion quality"
 * page. Laptop-only: the counts come from SQL on the laptop, by kind of pair, prompt
 * version and model, so prompts and thresholds can be tuned (ARCHITECTURE §8).
 */

import type { components } from "./api-types";
import { apiJson } from "./http";

export type StatsRow = components["schemas"]["SuggestionStatsRow"];

export function fetchSuggestionStats(): Promise<StatsRow[]> {
  return apiJson<components["schemas"]["SuggestionStatsOut"]>("/api/links/stats").then((out) => out.rows);
}

export interface StatsGroup {
  /** "link_judge v1 · qwen3.5:4b" */
  label: string;
  rows: StatsRow[];
  total: StatsRow;
}

const COUNTS = ["judged", "related", "suggested", "kept", "dismissed", "faded", "waiting", "removed"] as const;

function keepRate(kept: number, dismissed: number): number | null {
  return kept + dismissed === 0 ? null : kept / (kept + dismissed);
}

/** Rows grouped by prompt and model, in the laptop's order, each with its total. */
export function groupStats(rows: StatsRow[]): StatsGroup[] {
  const groups = new Map<string, StatsGroup>();
  for (const row of rows) {
    const label = `${row.prompt_name} ${row.prompt_version} · ${row.model}`;
    let group = groups.get(label);
    if (!group) {
      const total = { ...row, pair_type: "all" };
      for (const key of COUNTS) total[key] = 0;
      group = { label, rows: [], total };
      groups.set(label, group);
    }
    group.rows.push(row);
    for (const key of COUNTS) group.total[key] += row[key];
  }
  for (const group of groups.values()) {
    group.total.keep_rate = keepRate(group.total.kept, group.total.dismissed);
  }
  return [...groups.values()];
}

/** "idea-source" → "idea ↔ source" */
export function pairLabel(pairType: string): string {
  return pairType.split("-").join(" ↔ ");
}

/** "60% kept", or "Nothing decided yet". */
export function keepRateLine(row: StatsRow): string {
  return row.keep_rate === null ? "Nothing decided yet" : `${Math.round(row.keep_rate * 100)}% kept`;
}

/** "5 suggested · 3 kept · 2 dismissed · 1 faded", leaving out what's zero. */
export function countsLine(row: StatsRow): string {
  const parts: [number, string][] = [
    [row.suggested, "suggested"],
    [row.kept, "kept"],
    [row.dismissed, "dismissed"],
    [row.faded, "faded"],
    [row.waiting, "waiting"],
    [row.removed, "unlinked"],
  ];
  const shown = parts.filter(([n], i) => i === 0 || n > 0).map(([n, word]) => `${n} ${word}`);
  return shown.join(" · ");
}

/** "8 pairs judged, 5 related" */
export function judgedLine(row: StatsRow): string {
  return `${row.judged} ${row.judged === 1 ? "pair" : "pairs"} judged, ${row.related} related`;
}
