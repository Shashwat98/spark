import { useEffect, useRef, useState } from "react";

import { SisyphusScene } from "./SisyphusScene";
import { type Quote, quoteForThisLaunch } from "./quotes";

const reducedMotion = () =>
  typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

interface LoadingScreenProps {
  /** The real reason, in accent: "Waking the laptop…", "Syncing 24 changes…" (SCREENS §1). */
  status?: string;
  onDismiss: () => void;
  /** Force the still frame (otherwise it follows prefers-reduced-motion). */
  still?: boolean;
  /** Fixed quote, for the styleguide and tests. */
  quote?: Quote;
  /** Taking over from index.html's first frame (D-058): the drawing is already on screen,
   * so only the words fade in. */
  fromSplash?: boolean;
}

/**
 * The Sisyphus loading screen (SCREENS.md §1, design-system.md §6): a quote set like a
 * page from a book, the planet anchored to the bottom edge and bleeding off-screen, and a
 * quiet status line on the planet's surface. A tap anywhere continues; for keyboards and
 * screen readers, "Tap anywhere to continue" is the real button and has focus.
 */
export function LoadingScreen({ status, onDismiss, still, quote: fixed, fromSplash = false }: LoadingScreenProps) {
  const fade = fromSplash ? "loader" : "";
  const [quote] = useState(() => fixed ?? quoteForThisLaunch());
  const [isStill] = useState(() => still ?? reducedMotion());
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    // Focus for keyboards and screen readers, without drawing the ring for a pointer user.
    button.current?.focus({ preventScroll: true, focusVisible: false } as FocusOptions);
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onDismiss();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onDismiss]);

  return (
    // The whole screen is the tap target (SCREENS §1); the button below is its accessible twin.
    <div
      onClick={onDismiss}
      className={`${fromSplash ? "" : "loader"} fixed inset-0 z-50 flex flex-col items-center overflow-hidden`}
      aria-labelledby="loader-quote"
    >
      <figure className={`${fade} mx-auto mt-[14dvh] w-full max-w-[560px] px-gutter text-center`}>
        <blockquote id="loader-quote" className="type-quote">
          {quote.text}
        </blockquote>
        <figcaption className="mt-5">
          <span className="font-ui text-[0.875rem] font-medium">
            {quote.author} · <cite className="font-display italic">{quote.work}</cite> {quote.locator}
          </span>
          <span className="type-caption mt-1 block">tr. {quote.translator}</span>
        </figcaption>
      </figure>

      <div className="relative mt-auto w-full">
        <SisyphusScene
          still={isStill}
          className="mx-auto block h-[min(310px,46dvh)] w-full lg:h-[min(420px,52dvh)]"
        />
        <div
          className={`${fade} absolute inset-x-0 bottom-[max(14px,env(safe-area-inset-bottom))] flex flex-col items-center px-gutter text-center`}
        >
          {status && (
            <p role="status" aria-live="polite" className="type-meta text-accent">
              {status}
            </p>
          )}
          <button
            ref={button}
            type="button"
            onClick={(event) => {
              event.stopPropagation();
              onDismiss();
            }}
            // Very light by design (D-058): the whole screen is the tap target, so this is a hint.
            className="type-caption min-h-tap rounded-full px-4 text-ink-dim"
          >
            Tap anywhere to continue
          </button>
        </div>
      </div>
    </div>
  );
}
