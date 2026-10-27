/**
 * The research matches feed (P2-16, SCREENS §5, D-079, D-082), read from the device: a
 * match is the radar's suggested edge between a paper it found (a `source` node with
 * `metadata.radar`, `status: "suggested"` until kept) and an idea. Keep, dismiss and their
 * Undo go through the repository, so they work offline and sync later.
 *
 * - **New:** every undecided match (suggested, not faded). Nothing marks one as seen.
 * - **Kept:** the paper is in the brain (`active`), linked to its idea by the kept edge.
 * - **Undo of Keep** puts the paper back as a suggestion; sync accepts that for radar papers
 *   only (D-082).
 */

import { type SparkDB, type SyncRow, getDB } from "./db";
import { isLiveSuggestion } from "./links";
import type { RadarStatus } from "./radar";
import { update } from "./repo";
import { timeAgo } from "./time";
import { showToast } from "./toast";

export type MatchState = "new" | "kept" | "dismissed";

export interface ResearchMatch {
  edge: SyncRow;
  paper: SyncRow;
  idea: SyncRow;
  state: MatchState;
}

const meta = (node: SyncRow) => (node.metadata ?? {}) as Record<string, unknown>;

export function isRadarPaper(node: SyncRow | undefined): node is SyncRow {
  return Boolean(node) && node!.type === "source" && "radar" in meta(node!);
}

const live = (node: SyncRow | undefined): node is SyncRow =>
  Boolean(node) && !node!.deleted_at && node!.status !== "archived";

/** Every match on the device, newest found first. Faded suggestions are left out. */
export function researchMatches(nodes: Map<string, SyncRow>, edges: SyncRow[], now: Date = new Date()): ResearchMatch[] {
  const out: ResearchMatch[] = [];
  for (const edge of edges) {
    if (edge.deleted_at) continue;
    const [a, b] = [nodes.get(String(edge.src)), nodes.get(String(edge.dst))];
    const paper = isRadarPaper(a) ? a : isRadarPaper(b) ? b : undefined;
    const idea = paper === a ? b : a;
    if (!paper || !live(paper) || !live(idea) || idea.type !== "idea") continue;
    let state: MatchState;
    if (edge.status === "kept") state = "kept";
    else if (edge.status === "dismissed") state = "dismissed";
    else if (isLiveSuggestion(edge, now)) state = "new";
    else continue;
    out.push({ edge, paper, idea, state });
  }
  return out.sort((x, y) => Date.parse(y.edge.created_at) - Date.parse(x.edge.created_at) || x.edge.id.localeCompare(y.edge.id));
}

export function newCount(matches: ResearchMatch[]): number {
  return matches.filter((m) => m.state === "new").length;
}

/** "Research · 3 new", or "Research" when there's nothing new (SCREENS §5.1). */
export function chipText(count: number): string {
  return count > 0 ? `Research · ${count} new` : "Research";
}

/** "arXiv · 2026" (SCREENS §5.2). */
export function paperSource(paper: SyncRow): string {
  const m = meta(paper);
  return [m.site, m.year].filter((p) => p !== undefined && p !== null && p !== "").join(" · ");
}

/** "First Author, Second Author et al." */
export function authorsLine(paper: SyncRow): string {
  const authors = Array.isArray(meta(paper).authors) ? (meta(paper).authors as string[]) : [];
  return authors.length > 2 ? `${authors.slice(0, 2).join(", ")} et al.` : authors.join(", ");
}

/** Keep: the paper joins the brain with a kept link to its idea. Toast "Added to your brain · Undo". */
export async function keepMatch(match: ResearchMatch, db: SparkDB = getDB()): Promise<void> {
  await update("edges", match.edge.id, { status: "kept" }, db);
  if (match.paper.status === "suggested") await update("nodes", match.paper.id, { status: "active" }, db);
  showToast("Added to your brain", () => void unkeepMatch(match, db));
}

/** Undo of Keep: the paper is a suggestion again, and so is the match (D-082). */
export async function unkeepMatch(match: ResearchMatch, db: SparkDB = getDB()): Promise<void> {
  await update("edges", match.edge.id, { status: "suggested" }, db);
  await update("nodes", match.paper.id, { status: "suggested" }, db);
}

/** Dismiss: the paper never resurfaces for that idea. Toast "Dismissed · Undo". */
export async function dismissMatch(match: ResearchMatch, db: SparkDB = getDB()): Promise<void> {
  await update("edges", match.edge.id, { status: "dismissed" }, db);
  showToast("Dismissed", () => void update("edges", match.edge.id, { status: "suggested" }, db));
}

// ---------------------------------------------------------------- when the radar last looked

const LAST_CHECK = "spark.radar.lastCheck";

export interface LastCheck {
  at: string;
  trigger: string | null;
}

/** Remember the radar's last run, so the caption can still say it with the laptop away. */
export function rememberCheck(status: RadarStatus | undefined): void {
  if (!status?.last_run_at) return;
  try {
    localStorage.setItem(LAST_CHECK, JSON.stringify({ at: status.last_run_at, trigger: status.trigger ?? null }));
  } catch {
    // not remembered; the offline caption falls back to its plain form
  }
}

export function lastCheck(): LastCheck | null {
  try {
    const raw = JSON.parse(localStorage.getItem(LAST_CHECK) ?? "null") as LastCheck | null;
    return raw && typeof raw.at === "string" ? raw : null;
  } catch {
    return null;
  }
}

const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });

/**
 * The caption under the title (SCREENS §5.2, §5.4): "New papers related to your ideas ·
 * checked overnight | 2 h ago", or offline "Last checked 14 Oct · new matches when the
 * laptop's back".
 */
export function researchCaption(check: LastCheck | null, offline: boolean, now: Date = new Date()): string {
  if (offline) {
    return check
      ? `Last checked ${day.format(new Date(check.at))} · new matches when the laptop’s back`
      : "New matches when the laptop’s back";
  }
  if (!check) return "New papers related to your ideas · not checked yet";
  const when = check.trigger === "nightly" ? "overnight" : timeAgo(check.at, now);
  return `New papers related to your ideas · checked ${when}`;
}
