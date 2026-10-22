import { useEffect, useRef, useState } from "react";

import { LoadingGate } from "./gate";

/**
 * Show the loader while `ready` hasn't settled, under the rules in gate.ts.
 * Returns whether it's visible and a dismiss function for taps.
 */
export function useLoadingGate(ready: Promise<unknown>): { visible: boolean; dismiss: () => void } {
  const [visible, setVisible] = useState(false);
  const gate = useRef<LoadingGate | null>(null);

  useEffect(() => {
    const current = new LoadingGate(setVisible);
    gate.current = current;
    current.start();
    void ready.finally(() => current.ready());
    return () => current.dismiss();
  }, [ready]);

  return { visible, dismiss: () => gate.current?.dismiss() };
}
