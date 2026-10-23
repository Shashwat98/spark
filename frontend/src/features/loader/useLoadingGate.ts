import { useEffect, useRef, useState } from "react";

import { LoadingGate } from "./gate";

interface Options {
  /** Show at once (a cold start, D-058), holding until `holdMs` after `shownAt`. */
  immediate?: { shownAt: number; holdMs: number };
}

/**
 * Show the loader while `ready` hasn't settled, under the rules in gate.ts.
 * Returns whether it's visible and a dismiss function for taps.
 */
export function useLoadingGate(
  ready: Promise<unknown>,
  { immediate }: Options = {},
): { visible: boolean; dismiss: () => void } {
  // Visible from the very first render on a cold start, so the app never flashes first.
  const [visible, setVisible] = useState(Boolean(immediate));
  const gate = useRef<LoadingGate | null>(null);
  const shownAt = immediate?.shownAt;
  const holdMs = immediate?.holdMs;

  useEffect(() => {
    const current = new LoadingGate(setVisible, undefined, holdMs);
    gate.current = current;
    if (shownAt !== undefined) current.showNow(shownAt);
    else current.start();
    void ready.finally(() => current.ready());
    return () => current.dispose(); // StrictMode re-runs this; hiding here would flash the app
  }, [ready, shownAt, holdMs]);

  return { visible, dismiss: () => gate.current?.dismiss() };
}
