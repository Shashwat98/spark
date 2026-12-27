/**
 * Quick capture's state (SCREENS.md §3): one sheet for the whole app, opened from any
 * entry point with a type or a share pre-fill. The fields live in one draft object, so
 * switching type keeps the text (it moves to the new type's main field), and closing with
 * content keeps the draft on the device for next time. A PDF's file is kept beside the
 * draft (`meta`) until it's saved, so a closed sheet keeps it too (P2-09).
 */

import { useSyncExternalStore } from "react";

import { getDB, getMeta, setMeta } from "../../lib/db";
import { dayKey } from "../../lib/dates";
import { MAX_FILE_BYTES, pdfPageCount } from "../../lib/files";
import type { CaptureType, DraftFile, Prefill } from "./rules";

export interface CaptureDraft {
  type: CaptureType;
  /** The type's main field: thought text, link URL, quick-log text or task title. */
  main: string;
  thoughtKind: "idea" | "note";
  /** A link's note. */
  note: string;
  /** A link's shared title, if any. */
  title: string | null;
  areaId: string | null;
  trackerId: string | null;
  starts: "today" | "tomorrow" | "pick";
  pickDate: string;
  /** A task's time, "HH:MM", or "" for none (P3-12). */
  time: string;
  repeatDays: number[];
  /** "Shared from YouTube". */
  source: string | null;
  fileName: string | null;
  /** The PDF picked or shared (its bytes are kept with `stageFile`). */
  file: DraftFile | null;
  /** A link's "Also save the PDF"; null until changed (then the default applies). */
  savePdf: boolean | null;
  /** Items chosen in "Link it to these?" (P2-21): linked once it's saved. */
  links: { id: string; title: string }[];
}

export function blankDraft(type: CaptureType = "thought"): CaptureDraft {
  return {
    type,
    main: "",
    thoughtKind: "idea",
    note: "",
    title: null,
    areaId: null,
    trackerId: null,
    starts: "today",
    pickDate: dayKey(),
    time: "",
    repeatDays: [],
    source: null,
    fileName: null,
    file: null,
    savePdf: null,
    links: [],
  };
}

export const hasContent = (d: CaptureDraft) => d.main.trim() !== "" || d.note.trim() !== "" || d.file !== null;

// ---------------------------------------------------------------- open / close

export interface CaptureRequest {
  /** Which type to open on. Ignored when a draft is waiting: the draft comes back as it was. */
  type?: CaptureType;
  /** The last-used type (long-press on the dock "+"). */
  lastUsed?: boolean;
  prefill?: Prefill;
  /** A task at this day and time ("HH:MM"): an empty place tapped on the calendar (P3-14). */
  slot?: { day: string; time: string };
}

/** The open sheet's request, or null. A new object on every open, so the sheet re-initialises. */
export type OpenCapture = CaptureRequest & { serial: number };

let current: OpenCapture | null = null;
let serial = 0;
const listeners = new Set<() => void>();
const emit = () => listeners.forEach((l) => l());

export function openCapture(req: CaptureRequest = {}): void {
  current = { ...req, serial: ++serial };
  emit();
}

export function closeCapture(): void {
  current = null;
  emit();
}

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => void listeners.delete(listener);
};
const read = () => current;

export function useCaptureRequest(): OpenCapture | null {
  return useSyncExternalStore(subscribe, read, read);
}

// ---------------------------------------------------------------- drafts and the last-used type

const DRAFT = "capture.draft";
const DRAFT_FILE = "capture.draft_file";
const LAST_TYPE = "capture.last_type";

export interface StagedFile {
  blob: Blob;
  name: string;
}

export const loadDraft = () => getMeta<CaptureDraft>(getDB(), DRAFT);
export async function saveDraft(draft: CaptureDraft | null): Promise<void> {
  await setMeta(getDB(), DRAFT, draft);
  if (!draft?.file) await setMeta(getDB(), DRAFT_FILE, null);
}
export const loadDraftFile = () => getMeta<StagedFile | null>(getDB(), DRAFT_FILE);

/**
 * Keep a picked or shared PDF on the device for the draft. One over 50 MB isn't kept: the
 * sheet says so instead (D-066).
 */
export async function stageFile(blob: Blob, name: string): Promise<DraftFile> {
  const tooBig = blob.size > MAX_FILE_BYTES;
  await setMeta(getDB(), DRAFT_FILE, tooBig ? null : { blob, name });
  return { name, size: blob.size, pages: tooBig ? null : await pdfPageCount(blob).catch(() => null) };
}
export const lastUsedType = async () => (await getMeta<CaptureType>(getDB(), LAST_TYPE)) ?? "thought";
export const rememberType = (type: CaptureType) => setMeta(getDB(), LAST_TYPE, type);

/** What the sheet opens with, and whether it's a restored draft. */
export async function initialDraft(req: CaptureRequest): Promise<{ draft: CaptureDraft; restored: boolean }> {
  if (req.prefill) {
    const p = req.prefill;
    return {
      draft: {
        ...blankDraft(p.type),
        main: p.main,
        note: p.note,
        title: p.title,
        source: p.source,
        fileName: p.fileName ?? null,
        file: p.file ?? null,
      },
      restored: false,
    };
  }
  const saved = await loadDraft();
  if (req.slot) {
    // A draft that was waiting comes back as it was, so a stray tap never loses it; a task's
    // (or one switched to a task) is now at this time.
    const waiting = saved && hasContent(saved) ? saved : null;
    const at = { starts: "pick" as const, pickDate: req.slot.day, time: req.slot.time };
    return { draft: { ...blankDraft("task"), ...waiting, ...at }, restored: waiting !== null };
  }
  if (saved && hasContent(saved)) return { draft: { ...blankDraft(), ...saved }, restored: true };
  return { draft: blankDraft(req.lastUsed ? await lastUsedType() : (req.type ?? "thought")), restored: false };
}
