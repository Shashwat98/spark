/**
 * Files on the device (P2-09, D-075). A PDF captured on the phone waits here, in the
 * Dexie `files` store, until the laptop has its attachment row; then the sync engine
 * uploads it (`PUT /api/attachments/{id}/file`) and deletes the copy once the laptop
 * confirms it. Offline, it simply waits.
 *
 * - The laptop checks the file against the row's sha256 and size, so it's hashed here first.
 * - A file whose attachment is undone (tombstoned) is dropped, never sent.
 * - The laptop not having DATA_DIR yet (503) or not having the row yet (404) means "later".
 *   A file it refuses (422) goes to "needs a look" with its reason and isn't retried.
 */

import { type SparkDB, type StoredFile } from "./db";
import { Refused, SignedOut, Unreachable } from "./http";

export const MAX_FILE_BYTES = 50 * 1024 * 1024; // D-066
export const PDF = "application/pdf";

/** The file's sha256, as 64 lower-case hex characters. */
export async function sha256Hex(blob: Blob): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", await blob.arrayBuffer());
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/**
 * The page count, when the PDF says it plainly: a linearized file's /N, or its page objects.
 * Modern PDFs often compress these, and then it's null; the laptop counts properly later.
 */
export async function pdfPageCount(blob: Blob): Promise<number | null> {
  const text = new TextDecoder("latin1").decode(await blob.arrayBuffer());
  const linearized = /\/Linearized\s[^>]*?\/N\s+(\d+)/.exec(text.slice(0, 2048));
  if (linearized) return Number(linearized[1]);
  const pages = text.match(/\/Type\s*\/Page(?![A-Za-z])/g)?.length ?? 0;
  return pages > 0 ? pages : null;
}

/** "12 pages · 2.4 MB", or just the size. */
export function fileFacts(size: number, pages: number | null): string {
  const mb = size / (1024 * 1024);
  const sized = mb >= 1 ? `${mb.toFixed(1)} MB` : `${Math.max(1, Math.round(size / 1024))} KB`;
  return pages ? `${pages} ${pages === 1 ? "page" : "pages"} · ${sized}` : sized;
}

// ---------------------------------------------------------------- uploads

/** "done": the laptop has it. "later": try again on a later sync. Throws Refused for a 4xx. */
export type UploadOutcome = "done" | "later";
export type Upload = (attachmentId: string, blob: Blob) => Promise<UploadOutcome>;

export function httpUpload(fetchImpl: typeof fetch = (...args) => fetch(...args)): Upload {
  return async (attachmentId, blob) => {
    let response: Response;
    try {
      response = await fetchImpl(`/api/attachments/${attachmentId}/file`, {
        method: "PUT",
        headers: { "Content-Type": blob.type || PDF },
        body: blob,
        credentials: "same-origin",
        cache: "no-store",
      });
    } catch (error) {
      throw new Unreachable(String(error));
    }
    if (response.status === 401) throw new SignedOut();
    // No DATA_DIR on the laptop yet (503), or the row hasn't reached it (404): wait.
    if (response.status === 503 || response.status === 404) return "later";
    if (response.status >= 400 && response.status < 500) {
      const body = (await response.json().catch(() => ({}))) as { detail?: unknown };
      throw new Refused(response.status, typeof body.detail === "string" ? body.detail : "The laptop refused the file.");
    }
    if (!response.ok) throw new Unreachable(`HTTP ${response.status}`);
    return "done";
  };
}

/** Files still to upload (the pill's "waiting to sync" counts them). */
export function waitingFiles(db: SparkDB): Promise<number> {
  return db.files.filter((file) => !file.refused).count();
}

/** Keep a captured file until it uploads (inside the caller's transaction). */
export function keepFile(db: SparkDB, file: StoredFile): Promise<string> {
  return db.files.put(file);
}

/**
 * Upload every waiting file whose attachment row the laptop already has (it's out of the
 * outbox). Returns how many were uploaded. Network trouble and signing out propagate, so
 * the sync engine reports them like any other sync failure.
 */
export async function uploadFiles(db: SparkDB, upload: Upload): Promise<number> {
  let uploaded = 0;
  for (const file of await db.files.toArray()) {
    if (file.refused) continue;
    const row = await db.attachments.get(file.id);
    if (!row || row.deleted_at || row.storage_path) {
      await db.files.delete(file.id); // undone, or the laptop has it already
      continue;
    }
    const queued = await db.outbox.where("[table+row_id]").equals(["attachments", file.id]).count();
    if (queued > 0) continue; // its row goes first (D-068)
    let outcome: UploadOutcome;
    try {
      outcome = await upload(file.id, file.blob);
    } catch (error) {
      if (!(error instanceof Refused)) throw error;
      await db.transaction("rw", db.files, db.rejected, async () => {
        await db.files.update(file.id, { refused: error.message });
        await db.rejected.add({
          table: "attachments",
          row_id: file.id,
          row,
          reason: error.message,
          rejected_at: new Date().toISOString(),
        });
      });
      continue;
    }
    if (outcome === "done") {
      await db.files.delete(file.id);
      uploaded++;
    }
  }
  return uploaded;
}
