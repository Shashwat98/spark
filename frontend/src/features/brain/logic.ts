/**
 * The Brain tab's small rules, kept out of the components so they can be tested: the
 * search's ranking and the mobile sheet's snaps (P2-15, SCREENS §4.7–4.8).
 */

import type { SyncRow } from "../../lib/db";
import { normaliseTitle } from "../../lib/wikilinks";

const SHOWN = 8;

/** Title matches (prefix matches first), or the newest nodes when nothing is typed. */
export function searchTitles(nodes: SyncRow[], query: string, limit = SHOWN): SyncRow[] {
  const key = normaliseTitle(query);
  const newest = (a: SyncRow, b: SyncRow) => Date.parse(b.created_at) - Date.parse(a.created_at);
  if (!key) return [...nodes].sort(newest).slice(0, limit);
  return nodes
    .filter((n) => normaliseTitle(String(n.title ?? "")).includes(key))
    .sort((a, b) => {
      const pa = normaliseTitle(String(a.title)).startsWith(key) ? 0 : 1;
      const pb = normaliseTitle(String(b.title)).startsWith(key) ? 0 : 1;
      return pa - pb || newest(a, b);
    })
    .slice(0, limit);
}

// ---------------------------------------------------------------- the sheet

export type Snap = "peek" | "default" | "full";

export const ORDER: Snap[] = ["peek", "default", "full"];
/** The sheet's height for a snap, given the height it can use (above the tab bar). */
export function snapHeight(snap: Snap, room: number): number {
  if (snap === "peek") return Math.min(120, room);
  if (snap === "default") return Math.min(326, room * 0.6);
  return room * 0.9;
}

/** The snap nearest a dragged height. */
export function nearestSnap(height: number, room: number): Snap {
  return ORDER.reduce((best, snap) =>
    Math.abs(snapHeight(snap, room) - height) < Math.abs(snapHeight(best, room) - height) ? snap : best,
  );
}
