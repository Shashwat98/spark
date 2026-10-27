/**
 * Theme: light, dark, or following the system (DESIGN.md §9.2).
 *
 * `data-theme` on <html> is always set to the *resolved* theme, so CSS tokens and
 * Tailwind's `dark:` variant agree. The choice is a per-device preference (D-030),
 * kept in localStorage; index.html applies it before first paint to avoid a flash.
 */

export type ThemeChoice = "system" | "light" | "dark";
export type Theme = "light" | "dark";

export const THEME_STORAGE_KEY = "spark.theme";

const darkQuery = (): MediaQueryList | null =>
  typeof window === "undefined" ? null : window.matchMedia("(prefers-color-scheme: dark)");

export function parseThemeChoice(value: string | null | undefined): ThemeChoice {
  return value === "light" || value === "dark" ? value : "system";
}

export function resolveTheme(choice: ThemeChoice, systemPrefersDark: boolean): Theme {
  if (choice === "system") return systemPrefersDark ? "dark" : "light";
  return choice;
}

export function getThemeChoice(): ThemeChoice {
  try {
    return parseThemeChoice(localStorage.getItem(THEME_STORAGE_KEY));
  } catch {
    return "system"; // storage can be blocked; following the system is the safe default
  }
}

/** A theme a screen insists on for now (the journal's "Always dark", D-083), over the choice. */
let forced: Theme | null = null;

/** Force a theme while a screen is showing (null hands back to the person's choice). */
export function forceTheme(theme: Theme | null): Theme {
  forced = theme;
  return applyTheme();
}

export function applyTheme(choice: ThemeChoice = getThemeChoice()): Theme {
  const theme = forced ?? resolveTheme(choice, darkQuery()?.matches ?? false);
  document.documentElement.dataset.theme = theme;
  // The phone's status bar follows the app's paper, including a theme chosen in Settings
  // that differs from the system's (index.html's two meta tags only know the system).
  const paper = getComputedStyle(document.documentElement).getPropertyValue("--paper").trim();
  if (paper) {
    document.querySelectorAll('meta[name="theme-color"]').forEach((meta) => meta.setAttribute("content", paper));
  }
  return theme;
}

export function setThemeChoice(choice: ThemeChoice): Theme {
  try {
    if (choice === "system") localStorage.removeItem(THEME_STORAGE_KEY);
    else localStorage.setItem(THEME_STORAGE_KEY, choice);
  } catch {
    // Not persisted, but still applied for this visit.
  }
  return applyTheme(choice);
}

/** Re-resolve when the system theme changes while following it. Returns an unsubscribe. */
export function followSystemTheme(onChange?: (theme: Theme) => void): () => void {
  const query = darkQuery();
  if (!query) return () => {};
  const listener = () => {
    if (getThemeChoice() === "system") onChange?.(applyTheme("system"));
  };
  query.addEventListener("change", listener);
  return () => query.removeEventListener("change", listener);
}
