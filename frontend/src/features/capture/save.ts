/**
 * Saving a capture (SCREENS.md §3.6): one local write through the repository, queued for
 * sync, whatever the connection. Thoughts and links become unprocessed nodes (D-022,
 * D-043), a quick log is a `quick_log` event (with `payload.tracker_id`, D-028), and a
 * task is a one-off task or a repeating one (D-029, D-042). A PDF is a source node with no
 * address, its attachment row and the file itself, kept on the device until it uploads
 * (P2-09, D-075). A link to a paper or a PDF says whether to keep the PDF (`save_pdf`).
 */

import { type DayKey, addDays, dayKey } from "../../lib/dates";
import { normaliseRrule } from "../../lib/recurrence";
import { type SyncRow, type SyncTable, getDB } from "../../lib/db";
import { MAX_FILE_BYTES, PDF, keepFile, sha256Hex } from "../../lib/files";
import { linkNodes } from "../../lib/links";
import { create, remove } from "../../lib/repo";
import { startTime } from "../today/taskEdit";
import { deriveTitle, fileTitle, linkHasPdf, linkMetadata, normaliseUrl } from "./rules";
import { type CaptureDraft, loadDraftFile } from "./store";

const BYDAY = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];

/** Whether Save is enabled: the type's required field has content (§3.6). */
export function canSave(d: CaptureDraft): boolean {
  switch (d.type) {
    case "link":
      return normaliseUrl(d.main) !== null;
    case "pdf":
      return d.file !== null && d.file.size > 0 && d.file.size <= MAX_FILE_BYTES;
    default:
      return d.main.trim() !== "";
  }
}

/** The day a task starts on. */
export function startDay(d: CaptureDraft, today: DayKey = dayKey()): DayKey {
  if (d.starts === "tomorrow") return addDays(today, 1);
  if (d.starts === "pick" && /^\d{4}-\d{2}-\d{2}$/.test(d.pickDate)) return d.pickDate;
  return today;
}

/** The repeat rule for the chosen days (ISO weekdays), or null for a one-off task. */
export function repeatRule(days: readonly number[]): string | null {
  const unique = [...new Set(days)].filter((n) => n >= 1 && n <= 7).sort();
  if (unique.length === 0) return null;
  return normaliseRrule(unique.length === 7 ? "FREQ=DAILY" : `FREQ=WEEKLY;BYDAY=${unique.map((n) => BYDAY[n - 1]).join(",")}`);
}

/** The row a draft becomes. */
export function rowFor(d: CaptureDraft, today: DayKey = dayKey()): { table: SyncTable; fields: Record<string, unknown> } {
  const text = d.main.trim();
  switch (d.type) {
    case "thought":
      return {
        table: "nodes",
        fields: {
          type: d.thoughtKind,
          title: deriveTitle(text, null),
          body: text,
          area_id: d.areaId,
          private: false,
          source_url: null,
          status: "active",
          metadata: { processed: false },
        },
      };
    case "link": {
      const url = normaliseUrl(d.main)!;
      const note = d.note.trim() || null;
      return {
        table: "nodes",
        fields: {
          type: "source",
          title: d.title?.trim() || deriveTitle(note, url),
          body: note,
          area_id: d.areaId,
          private: false,
          source_url: url,
          status: "active",
          metadata: {
            processed: false,
            ...linkMetadata(url),
            ...(d.savePdf !== null || linkHasPdf(url) ? { save_pdf: d.savePdf ?? true } : {}),
          },
        },
      };
    }
    case "quick_log":
      return {
        table: "events",
        fields: {
          ts: new Date().toISOString(),
          kind: "quick_log",
          metric_id: null,
          task_id: null,
          node_id: null,
          value_num: null,
          value_text: text.slice(0, 5000),
          payload: d.trackerId ? { tracker_id: d.trackerId } : {},
        },
      };
    case "task": {
      const start = startDay(d, today);
      const rule = repeatRule(d.repeatDays);
      return {
        table: "tasks",
        fields: {
          title: text,
          notes: null,
          area_id: d.areaId,
          goal_id: null,
          due_date: rule ? null : start,
          starts_on: rule ? start : null,
          rrule: rule,
          est_minutes: null,
          start_time: startTime(d.time),
          status: "open",
        },
      };
    }
    default:
      throw new Error(`Can't save a ${d.type} capture yet.`);
  }
}

/** The PDF node, its attachment and the kept file, in one local transaction. */
async function savePdf(d: CaptureDraft): Promise<() => Promise<void>> {
  const staged = await loadDraftFile();
  if (!staged) throw new Error("The PDF isn't on this device any more; choose it again.");
  const sha256 = await sha256Hex(staged.blob); // before the transaction: hashing isn't IndexedDB work
  const db = getDB();
  const note = d.note.trim() || null;
  const saved = await db.transaction("rw", [db.nodes, db.attachments, db.outbox, db.files, db.meta], async () => {
    const node = await create("nodes", {
      type: "source",
      title: d.title?.trim() || fileTitle(staged.name),
      body: note,
      area_id: d.areaId,
      private: false,
      source_url: null,
      status: "active",
      metadata: { processed: false, kind: "pdf" },
    });
    const attachment = await create("attachments", {
      node_id: node.id,
      filename: staged.name.slice(0, 255),
      mime_type: PDF,
      size_bytes: staged.blob.size,
      sha256,
      storage_path: null,
    });
    await keepFile(db, { id: attachment.id, blob: staged.blob, name: staged.name, added_at: attachment.created_at });
    return { node: node.id, attachment: attachment.id };
  });
  return async () => {
    await remove("attachments", saved.attachment);
    await remove("nodes", saved.node);
    await db.files.delete(saved.attachment);
  };
}

/** Save the draft; returns Undo (a tombstone of what was saved, and its links). */
export async function saveCapture(d: CaptureDraft): Promise<() => Promise<void>> {
  if (d.type === "pdf") return savePdf(d);
  const { table, fields } = rowFor(d);
  const row = await create(table, fields);
  // "Link it to these?" (P2-21): the chips chosen become links once the capture exists.
  const edges: SyncRow[] = [];
  if (table === "nodes") {
    for (const link of d.links ?? []) if (link.id !== row.id) edges.push(await linkNodes(row.id, link.id));
  }
  return async () => {
    for (const edge of edges) await remove("edges", edge.id);
    await remove(table, row.id);
  };
}
