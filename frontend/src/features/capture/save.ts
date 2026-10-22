/**
 * Saving a capture (SCREENS.md §3.6): one local write through the repository, queued for
 * sync, whatever the connection. Thoughts and links become unprocessed nodes (D-022,
 * D-043), a quick log is a `quick_log` event (with `payload.tracker_id`, D-028), and a
 * task is a one-off task or a repeating one (D-029, D-042).
 */

import { type DayKey, addDays, dayKey } from "../../lib/dates";
import { normaliseRrule } from "../../lib/recurrence";
import { create, remove } from "../../lib/repo";
import type { SyncTable } from "../../lib/db";
import { deriveTitle, linkMetadata, normaliseUrl } from "./rules";
import type { CaptureDraft } from "./store";

const BYDAY = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];

/** Whether Save is enabled: the type's required field has content (§3.6). */
export function canSave(d: CaptureDraft): boolean {
  switch (d.type) {
    case "link":
      return normaliseUrl(d.main) !== null;
    case "pdf":
      return false; // TODO(phase-2): PDF capture needs file storage (D-022).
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
          metadata: { processed: false, ...linkMetadata(url) },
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
          status: "open",
        },
      };
    }
    default:
      throw new Error(`Can't save a ${d.type} capture yet.`);
  }
}

/** Save the draft; returns Undo (a tombstone of what was saved). */
export async function saveCapture(d: CaptureDraft): Promise<() => Promise<void>> {
  const { table, fields } = rowFor(d);
  const row = await create(table, fields);
  return async () => void (await remove(table, row.id));
}
