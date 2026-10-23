/**
 * Ways into quick capture that aren't buttons (SCREENS.md §3.1, D-036):
 * - Cmd/Ctrl + N. Browsers usually keep it for "new window" in a normal tab, but an
 *   installed app window may let the page have it, so we ask (preventDefault).
 * - Plain "N", but only when focus isn't in a text field, the editor or the quick-log box,
 *   so typing an "n" never opens anything. The UI names this one ("Capture (N)").
 * - An Android share: the service worker (public/share-target.js) keeps what was shared
 *   and sends the app to "/"; the app picks it up here and opens the sheet pre-filled. A
 *   shared PDF's bytes move from Cache Storage to the draft (P2-09).
 */

import { useEffect } from "react";

import { type SharedData, prefillFromShare } from "./rules";
import { openCapture, stageFile, useCaptureRequest } from "./store";

const TYPING = 'input, textarea, select, [contenteditable=""], [contenteditable="true"]';

export function isTyping(target: EventTarget | null): boolean {
  const closest = (target as Partial<Element> | null)?.closest;
  return typeof closest === "function" && closest.call(target, TYPING) !== null;
}

/** Whether a keydown should open capture. */
export function opensCapture(event: Pick<KeyboardEvent, "key" | "metaKey" | "ctrlKey" | "altKey" | "shiftKey" | "target" | "repeat">): boolean {
  if (event.repeat || event.key.toLowerCase() !== "n" || event.altKey) return false;
  if (event.metaKey || event.ctrlKey) return true;
  return !event.shiftKey && !isTyping(event.target);
}

export function useCaptureShortcuts(): void {
  const open = useCaptureRequest() !== null;
  useEffect(() => {
    if (open) return;
    const onKey = (event: KeyboardEvent) => {
      if (!opensCapture(event)) return;
      event.preventDefault();
      openCapture({ type: "thought" });
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);
}

// ---------------------------------------------------------------- the share target

export const SHARE_CACHE = "spark-share";
export const SHARE_KEY = "/share-target/pending";
export const SHARE_FILE_KEY = "/share-target/file";

export interface Share {
  data: SharedData;
  /** A shared PDF's bytes and name. */
  file: { blob: Blob; name: string } | null;
}

/** Take what the service worker kept from a share, if anything (once). */
export async function takeShare(): Promise<Share | null> {
  if (typeof caches === "undefined") return null;
  const cache = await caches.open(SHARE_CACHE);
  const response = await cache.match(SHARE_KEY);
  if (!response) return null;
  const fileResponse = await cache.match(SHARE_FILE_KEY);
  const data = (await response.json()) as SharedData;
  const file = fileResponse
    ? {
        blob: await fileResponse.blob(),
        name: decodeURIComponent(fileResponse.headers.get("x-file-name") ?? "") || "Shared.pdf",
      }
    : null;
  await Promise.all([cache.delete(SHARE_KEY), cache.delete(SHARE_FILE_KEY)]);
  return { data, file };
}

/** On start and whenever the app comes back to the front, open anything shared to it. */
export function useShareTarget(): void {
  useEffect(() => {
    const check = async () => {
      const shared = await takeShare().catch(() => null);
      if (!shared) return;
      const prefill = prefillFromShare(shared.data);
      if (prefill.type === "pdf" && shared.file) {
        prefill.file = await stageFile(shared.file.blob, shared.file.name);
      }
      openCapture({ prefill });
    };
    void check();
    const onVisible = () => {
      if (document.visibilityState === "visible") void check();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => document.removeEventListener("visibilitychange", onVisible);
  }, []);
}
