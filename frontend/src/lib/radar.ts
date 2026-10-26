/**
 * The research radar from Settings (P2-13, D-079): when it last looked for papers, and
 * "Check for papers now". Laptop-only, so it goes through the API. The matches feed
 * itself is P2-16 (SCREENS §5).
 */

import type { components } from "./api-types";
import type { ConnectionState } from "./connection";
import { laptopUnavailableReason } from "./connection";
import { apiJson } from "./http";
import { timeAgo } from "./time";

export type RadarStatus = components["schemas"]["RadarStatusOut"];
export type Match = components["schemas"]["MatchOut"];

export function fetchRadarStatus(): Promise<RadarStatus> {
  return apiJson<RadarStatus>("/api/radar/status");
}

export function runRadar(): Promise<RadarStatus> {
  return apiJson<RadarStatus>("/api/radar/run", { method: "POST" });
}

function count(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}

/** The radar's line in Settings. */
export function radarLine(status: RadarStatus, now: Date = new Date()): string {
  if (status.running) return "Checking arXiv and Semantic Scholar…";
  if (!status.has_queries) return "Spark looks for papers once your ideas have research forms.";
  if (!status.last_run_at) return "Not checked yet. Spark checks each night.";
  const when = status.trigger === "nightly" ? "overnight" : timeAgo(status.last_run_at, now);
  const parts = [`Checked ${when}`, count(status.papers_new ?? 0, "new paper", "new papers")];
  if (status.new_matches > 0) parts.push(count(status.new_matches, "new match", "new matches"));
  return parts.join(" · ");
}

/** A quiet note when Semantic Scholar was left out of the last run. */
export function radarNote(status: RadarStatus): string | null {
  return status.semantic_scholar === "rate_limited" && !status.running
    ? "Semantic Scholar was busy, so only arXiv was checked."
    : null;
}

/** Why "Check for papers now" can't run, or null when it can. */
export function radarBlocker(connection: ConnectionState, status: RadarStatus | undefined): string | null {
  const offline = laptopUnavailableReason(connection);
  if (offline) return offline;
  if (connection.signedOut) return "Sign in to check";
  if (status && !status.has_queries) return "No research forms yet";
  return null;
}
