/**
 * Toast (design-system.md §7, SCREENS.md §0): above the dock, solid surface, round, the
 * one shadow. Stays 5 s, the Undo window (D-036). Undo instead of confirmation dialogs:
 * every destructive or AI-applied action shows one with Undo.
 */

import { useEffect, useSyncExternalStore } from "react";

import { currentToast, dismissToast, subscribeToast } from "../lib/toast";

/** Render once, in the app shell. */
export function ToastRegion() {
  const message = useSyncExternalStore(subscribeToast, currentToast, currentToast);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") dismissToast();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div
      role="status"
      aria-live="polite"
      className="toast-region pointer-events-none fixed inset-x-0 z-30 flex justify-center px-gutter"
    >
      {message && (
        <div
          key={message.id}
          className="toast pointer-events-auto flex min-h-tap items-center gap-4 rounded-full bg-surface-solid py-1 pl-5 pr-2 type-body-s shadow-e1"
        >
          <span>{message.text}</span>
          {message.undo && (
            <button
              type="button"
              className="min-h-tap rounded-full px-3 font-semibold underline-offset-4 [@media(hover:hover)]:hover:underline"
              onClick={() => {
                message.undo?.();
                dismissToast(message.id);
              }}
            >
              Undo
            </button>
          )}
        </div>
      )}
    </div>
  );
}
