/**
 * What a cold start waits for before the app is usable: the fonts and the on-device
 * store. If it takes longer than ~400 ms, the Sisyphus loader shows (D-035).
 */

import { getDB } from "./db";

let ready: Promise<void> | null = null;

export function appReady(): Promise<void> {
  ready ??= Promise.all([document.fonts.ready, getDB().open()]).then(() => undefined);
  return ready;
}
