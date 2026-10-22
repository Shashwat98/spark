/**
 * Bottom sheet (design-system.md §7, SCREENS.md §3.2): solid surface, 22 px top corners,
 * the one shadow, a 36 × 4 grab handle, opening over --dur-move with no overshoot, over a
 * scrim. From tablet width up it's a centred 560 px dialog with all corners rounded.
 *
 * role="dialog" + aria-modal, labelled by its title; focus moves in on open, is trapped
 * inside, and returns to the opener on close. Esc, the scrim and ✕ close it.
 * TODO(P1-16): keep it above the on-screen keyboard with visualViewport.
 */

import { type ReactNode, useEffect, useId, useRef } from "react";

import { IconButton } from "./Button";

interface SheetProps {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  /** Pinned under the content, e.g. a caption and the Save button. */
  footer?: ReactNode;
  /** Shown above the title, e.g. "Shared from YouTube". */
  caption?: ReactNode;
}

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

export function Sheet({ open, onClose, title, children, footer, caption }: SheetProps) {
  const titleId = useId();
  const panel = useRef<HTMLDivElement>(null);
  const opener = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!open) return;
    opener.current = document.activeElement as HTMLElement | null;
    const node = panel.current;
    const first = node?.querySelector<HTMLElement>("[data-autofocus]") ?? node?.querySelector<HTMLElement>(FOCUSABLE);
    first?.focus();

    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.stopPropagation();
        onClose();
        return;
      }
      if (event.key !== "Tab" || !node) return;
      const items = [...node.querySelectorAll<HTMLElement>(FOCUSABLE)];
      if (items.length === 0) return;
      const [head, tail] = [items[0], items[items.length - 1]];
      if (event.shiftKey && document.activeElement === head) {
        event.preventDefault();
        tail?.focus();
      } else if (!event.shiftKey && document.activeElement === tail) {
        event.preventDefault();
        head?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      opener.current?.focus();
    };
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center sm:items-center">
      <div className="sheet-scrim absolute inset-0" onClick={onClose} aria-hidden="true" />
      <div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className={
          "sheet relative flex max-h-[92dvh] w-full flex-col bg-surface-solid shadow-e1 " +
          "rounded-t-l sm:max-w-[560px] sm:rounded-l"
        }
      >
        <div className="flex justify-center pt-2.5 sm:hidden" aria-hidden="true">
          <span className="h-1 w-9 rounded-full bg-line-strong" />
        </div>
        <header className="flex items-start gap-3 px-gutter pt-3 sm:pt-5">
          <div className="min-w-0 flex-1">
            {caption && <p className="type-caption">{caption}</p>}
            <h2 id={titleId} className="type-heading">
              {title}
            </h2>
          </div>
          <IconButton icon="close" label="Close" onClick={onClose} className="-mr-2 -mt-1" />
        </header>
        <div className="min-h-0 flex-1 overflow-y-auto px-gutter pb-5 pt-3">{children}</div>
        {footer && (
          <footer className="flex items-center gap-3 border-t border-line px-gutter py-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
            {footer}
          </footer>
        )}
      </div>
    </div>
  );
}
