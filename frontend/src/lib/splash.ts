/**
 * Sisyphus on every cold start (D-058). index.html paints his first frame (`#splash`)
 * before any JavaScript loads and records when; the loader then takes over in the same
 * place and holds until 8 s after that moment, or until a tap.
 *
 * Whether he shows is a per-device preference ("Sisyphus when Spark opens" in Settings),
 * stored like the theme (D-030). index.html reads the same key before first paint.
 */

export const LOADER_PREF_KEY = "spark.loaderOnOpen";
/** How long he stays on a cold start, from the moment the first frame was painted. */
export const COLD_START_HOLD_MS = 8_000; // D-059

interface SplashState {
  shownAt: number;
  skipped: boolean;
}

declare global {
  interface Window {
    __sparkSplash?: SplashState;
  }
}

export function loaderOnOpen(): boolean {
  try {
    return localStorage.getItem(LOADER_PREF_KEY) !== "off";
  } catch {
    return true;
  }
}

export function setLoaderOnOpen(on: boolean): void {
  try {
    if (on) localStorage.removeItem(LOADER_PREF_KEY);
    else localStorage.setItem(LOADER_PREF_KEY, "off");
  } catch {
    // Not saved; the next cold start uses the default.
  }
}

/**
 * The cold start's splash, if index.html showed one and it wasn't tapped away: when it
 * appeared (performance.now() time), for the loader to hold until COLD_START_HOLD_MS after.
 */
export function coldStartSplash(): { shownAt: number } | null {
  const state = typeof window === "undefined" ? undefined : window.__sparkSplash;
  if (!state || state.skipped) return null;
  return { shownAt: state.shownAt };
}

/** Remove the static first frame (the loader has taken its place, or isn't showing). */
export function removeSplash(): void {
  document.getElementById("splash")?.remove();
}
