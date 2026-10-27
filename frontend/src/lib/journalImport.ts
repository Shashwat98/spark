/**
 * Importing journal files (P2-18, D-084) from Settings. Each picked file goes to the laptop
 * as it is (`POST /api/ingest/journal-import`), which dates it, makes it a private entry
 * and reads it; the entries then arrive here with the next sync. Laptop-only, like the
 * export: it needs the laptop, and says so when it isn't there.
 */

import type { components } from "./api-types";
import type { ConnectionState } from "./connection";
import { laptopUnavailableReason } from "./connection";
import { apiJson } from "./http";

export type ImportResult = components["schemas"]["JournalImportOut"];

/** What the picker offers; the laptop says why anything else is skipped. */
export const JOURNAL_FILES = ".md,.markdown,.txt,text/markdown,text/plain";

/** Send one file. Its modified time dates it when nothing in the file does. */
export function importJournalFile(file: File, fetchImpl?: typeof fetch): Promise<ImportResult> {
  const params = new URLSearchParams({ filename: file.name });
  if (file.lastModified) params.set("modified", new Date(file.lastModified).toISOString());
  return apiJson<ImportResult>(
    `/api/ingest/journal-import?${params}`,
    { method: "POST", headers: { "Content-Type": "text/plain" }, body: file },
    fetchImpl,
  );
}

/** Send the files one at a time, oldest name first; a laptop that stops answering stops it. */
export async function importJournalFiles(
  files: File[],
  onProgress: (done: number) => void = () => {},
  fetchImpl?: typeof fetch,
): Promise<ImportResult[]> {
  const results: ImportResult[] = [];
  for (const file of [...files].sort((a, b) => a.name.localeCompare(b.name))) {
    results.push(await importJournalFile(file, fetchImpl));
    onProgress(results.length);
  }
  return results;
}

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

/** "Imported 12 entries · 2 updated · 3 already here · 1 skipped". */
export function importSummary(results: ImportResult[]): string {
  const count = (outcome: ImportResult["outcome"]) => results.filter((r) => r.outcome === outcome).length;
  const [created, updated, unchanged, skipped] = (["created", "updated", "unchanged", "skipped"] as const).map(count);
  const parts = [
    created ? `Imported ${plural(created!, "entry", "entries")}` : "",
    updated ? (created ? `${updated} updated` : `Updated ${plural(updated!, "entry", "entries")}`) : "",
    unchanged ? `${unchanged} already here` : "",
    skipped ? `${skipped} skipped` : "",
  ].filter(Boolean);
  return parts.length ? parts.join(" · ") : "Nothing to import";
}

/** Why importing can't run right now, or null when it can. */
export function importBlocker(connection: ConnectionState): string | null {
  const offline = laptopUnavailableReason(connection);
  if (offline) return offline;
  if (connection.signedOut) return "Sign in to import";
  return null;
}
