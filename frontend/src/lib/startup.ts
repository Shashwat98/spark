/**
 * What a cold start waits for before the app is usable. If it takes longer than ~400 ms,
 * the Sisyphus loader shows (D-035).
 * TODO(P1-12): also wait for the local store (Dexie) to open and the first read.
 */

let ready: Promise<void> | null = null;

export function appReady(): Promise<void> {
  ready ??= document.fonts.ready.then(() => undefined);
  return ready;
}
