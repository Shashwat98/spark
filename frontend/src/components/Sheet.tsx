/**
 * Bottom sheet (design-system.md §7, SCREENS.md §3.2): solid surface, 22 px top corners,
 * the one shadow, a 36 × 4 grab handle, opening over --dur-move with no overshoot, over a
 * scrim. From tablet width up it's a centred 560 px dialog with all corners rounded.
 *
 * role="dialog" + aria-modal, labelled by its title; focus moves in on open, is trapped
 * inside, and returns to the opener on close. Esc, the scrim and ✕ close it.
 *
 * When the on-screen keyboard opens, the sheet sits on top of it (SCREENS §3.2): it follows
 * the visual viewport, so the footer (the Save row) stays visible above the keyboard.
 */

import { type CSSProperties, type ReactNode, useEffect, useId, useRef, useState } from "react";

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
  /** Extra keys while open, e.g. Cmd/Ctrl + Enter to save. */
  onKeyDown?: (event: KeyboardEvent) => void;
}

/** How far the keyboard covers the bottom of the layout viewport, and the space left above it. */
function useKeyboardInset(active: boolean): CSSProperties | undefined {
  const [style, setStyle] = useState<CSSProperties>();
  useEffect(() => {
    const vv = window.visualViewport;
    if (!active || !vv) return;
    const update = () => {
      const covered = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
      setStyle(covered > 0 ? { bottom: covered, maxHeight: vv.height * 0.92 } : undefined);
    };
    update();
    vv.addEventListener("resize", update);
    vv.addEventListener("scroll", update);
    return () => {
      vv.removeEventListener("resize", update);
      vv.removeEventListener("scroll", update);
      setStyle(undefined);
    };
  }, [active]);
  return style;
}

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

export function Sheet({ open, onClose, title, children, footer, caption, onKeyDown }: SheetProps) {
  const titleId = useId();
  const panel = useRef<HTMLDivElement>(null);
  const opener = useRef<HTMLElement | null>(null);
  const keyboard = useKeyboardInset(open);
  // Kept in refs so a parent re-rendering (e.g. on every keystroke) doesn't re-run the
  // open effect, which would move focus back to the first field.
  const extraKeys = useRef(onKeyDown);
  const closeRef = useRef(onClose);
  useEffect(() => {
    extraKeys.current = onKeyDown;
    closeRef.current = onClose;
  }, [onKeyDown, onClose]);

  useEffect(() => {
    if (!open) return;
    opener.current = document.activeElement as HTMLElement | null;
    const node = panel.current;
    const first = node?.querySelector<HTMLElement>("[data-autofocus]") ?? node?.querySelector<HTMLElement>(FOCUSABLE);
    first?.focus();

    const onKey = (event: KeyboardEvent) => {
      extraKeys.current?.(event);
      if (event.defaultPrevented) return;
      if (event.key === "Escape") {
        event.stopPropagation();
        closeRef.current();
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
  }, [open]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center sm:items-center">
      <div className="sheet-scrim absolute inset-0" onClick={onClose} aria-hidden="true" />
      <div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        style={keyboard}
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
        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-gutter pb-5 pt-3">{children}</div>
        {footer && (
          <footer className="flex items-center gap-3 border-t border-line px-gutter py-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
            {footer}
          </footer>
        )}
      </div>
    </div>
  );
}
