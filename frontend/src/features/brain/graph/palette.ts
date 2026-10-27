/**
 * The graph's colours, read from the design tokens (design-system.md §1) so WebGL draws
 * with the same ink, paper and companion blue as the rest of the app, in either theme.
 */

import { useEffect, useState } from "react";

export interface Palette {
  ink: string;
  inkMuted: string;
  accent: string;
  paper: string;
}

const FALLBACK: Palette = { ink: "#2B1F12", inkMuted: "#5E4B31", accent: "#244E86", paper: "#EAD5AC" };

export function readPalette(): Palette {
  if (typeof document === "undefined") return FALLBACK;
  const style = getComputedStyle(document.documentElement);
  const token = (name: string, fallback: string) => style.getPropertyValue(name).trim() || fallback;
  return {
    ink: token("--ink", FALLBACK.ink),
    inkMuted: token("--ink-muted", FALLBACK.inkMuted),
    accent: token("--accent", FALLBACK.accent),
    paper: token("--paper", FALLBACK.paper),
  };
}

/** The palette, read again whenever the theme changes. */
export function usePalette(): Palette {
  const [palette, setPalette] = useState(readPalette);
  useEffect(() => {
    const update = () => setPalette(readPalette());
    const observer = new MutationObserver(update);
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    const query = window.matchMedia?.("(prefers-color-scheme: dark)");
    query?.addEventListener?.("change", update);
    return () => {
      observer.disconnect();
      query?.removeEventListener?.("change", update);
    };
  }, []);
  return palette;
}
