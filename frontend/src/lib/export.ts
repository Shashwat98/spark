/**
 * The laptop export (P1-18, D-031): Markdown, CSV and JSON plus a database backup, written
 * to EXPORT_DIR on the laptop, nightly and on demand from Settings. Laptop-only, so it's
 * read and run through the API rather than the device store.
 */

import type { components } from "./api-types";
import type { ConnectionState } from "./connection";
import { laptopUnavailableReason } from "./connection";
import { apiJson } from "./http";
import { timeAgo } from "./time";

export type ExportResult = components["schemas"]["ExportOut"];
export type ExportStatus = components["schemas"]["ExportStatus"];

export function fetchExportStatus(): Promise<ExportStatus> {
  return apiJson<ExportStatus>("/api/export");
}

export function runExport(): Promise<ExportResult> {
  return apiJson<ExportResult>("/api/export", { method: "POST" });
}

/** Why "Export everything" can't run right now, or null when it can. */
export function exportBlocker(connection: ConnectionState, status: ExportStatus | undefined): string | null {
  const offline = laptopUnavailableReason(connection);
  if (offline) return offline;
  if (connection.signedOut) return "Sign in to export";
  if (status && status.folder === null) return "Set EXPORT_DIR in the laptop’s .env first";
  return null;
}

/** "Last export 2 min ago, to C:\…\spark-export" ("overnight" for the nightly one). */
export function lastExportLine(last: ExportResult, now: Date = new Date()): string {
  const when = timeAgo(last.exported_at, now);
  return `Last export ${when}${last.trigger === "nightly" ? ", overnight" : ""}, to ${last.folder}`;
}

/** The one thing that can fail quietly: the database backup (e.g. Docker isn't running). */
export function backupProblem(last: ExportResult): string | null {
  return last.dump_error ? `The database backup didn’t run: ${last.dump_error}` : null;
}
