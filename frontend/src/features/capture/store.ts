/**
 * Quick capture's state (SCREENS.md §3): one sheet for the whole app, opened from any
 * entry point with a type or a share pre-fill. The fields live in one draft object, so
 * switching type keeps the text (it moves to the new type's main field), and closing with
 * content keeps the draft on the device for next time.
 */

import { useSyncExternalStore } from "react";

import { getDB, getMeta, setMeta } from "../../lib/db";
import { dayKey } from "../../lib/dates";
import type { CaptureType, Prefill } from "./rules";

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
  repeatDays: number[];
  /** "Shared from YouTube". */
  source: string | null;
  fileName: string | null;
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
    repeatDays: [],
    source: null,
    fileName: null,
  };
}

export const hasContent = (d: CaptureDraft) => d.main.trim() !== "" || d.note.trim() !== "";

// ---------------------------------------------------------------- open / close

export interface CaptureRequest {
  /** Which type to open on. Ignored when a draft is waiting: the draft comes back as it was. */
  type?: CaptureType;
  /** The last-used type (long-press on the dock "+"). */
  lastUsed?: boolean;
  prefill?: Prefill;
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
const LAST_TYPE = "capture.last_type";

export const loadDraft = () => getMeta<CaptureDraft>(getDB(), DRAFT);
export const saveDraft = (draft: CaptureDraft | null) => setMeta(getDB(), DRAFT, draft);
export const lastUsedType = async () => (await getMeta<CaptureType>(getDB(), LAST_TYPE)) ?? "thought";
export const rememberType = (type: CaptureType) => setMeta(getDB(), LAST_TYPE, type);

/** What the sheet opens with, and whether it's a restored draft. */
export async function initialDraft(req: CaptureRequest): Promise<{ draft: CaptureDraft; restored: boolean }> {
  if (req.prefill) {
    const p = req.prefill;
    return {
      draft: { ...blankDraft(p.type), main: p.main, note: p.note, title: p.title, source: p.source, fileName: p.fileName ?? null },
      restored: false,
    };
  }
  const saved = await loadDraft();
  if (saved && hasContent(saved)) return { draft: { ...blankDraft(), ...saved }, restored: true };
  return { draft: blankDraft(req.lastUsed ? await lastUsedType() : (req.type ?? "thought")), restored: false };
}
