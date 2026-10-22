/**
 * The capture "+" (SCREENS.md §3.1): tap opens quick capture on Thought (or a waiting
 * draft); a long press opens it on the last-used type. Today's dock has the primary
 * 50 px one; screen headers and the desktop rail have a quieter 44 px one.
 */

import { useRef } from "react";

import { IconButton } from "../../components/Button";
import { openCapture } from "./store";

const LONG_PRESS_MS = 500;

export function CaptureButton({ variant = "secondary", className }: { variant?: "primary" | "secondary"; className?: string }) {
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const longPressed = useRef(false);
  const cancel = () => clearTimeout(timer.current);
  return (
    <IconButton
      icon="plus"
      label="Capture"
      title="Capture (N)"
      variant={variant}
      size={variant === "primary" ? 50 : 44}
      className={className}
      onPointerDown={() => {
        longPressed.current = false;
        timer.current = setTimeout(() => {
          longPressed.current = true;
          openCapture({ lastUsed: true });
        }, LONG_PRESS_MS);
      }}
      onPointerUp={cancel}
      onPointerLeave={cancel}
      onPointerCancel={cancel}
      onContextMenu={(e) => e.preventDefault()}
      onClick={() => {
        if (!longPressed.current) openCapture({ type: "thought" });
        longPressed.current = false;
      }}
    />
  );
}
