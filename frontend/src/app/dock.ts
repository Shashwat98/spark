/**
 * The dock slot (SCREENS.md §2, DESIGN.md §5): on phones and tablets the bottom region
 * holds the tab bar, and a screen can put its own row above it (Today's quick-log field and
 * capture button) so the two share one fixed region with one top border. The shell owns
 * the element; a screen portals into it and reports the extra height it takes, which the
 * shell's bottom padding and the toast position both follow (`--dock-extra`).
 */

import { createContext, useContext, useEffect } from "react";

export const DockContext = createContext<HTMLElement | null>(null);

export function useDockSlot(): HTMLElement | null {
  return useContext(DockContext);
}

/** Reserve `px` of extra dock height while the calling screen is mounted. */
export function useDockHeight(px: number): void {
  useEffect(() => {
    const root = document.documentElement;
    root.style.setProperty("--dock-extra", `${px}px`);
    return () => void root.style.removeProperty("--dock-extra");
  }, [px]);
}
