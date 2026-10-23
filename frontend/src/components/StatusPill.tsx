import { Link } from "@tanstack/react-router";

import { type ConnectionState, describeConnection } from "../lib/connection";
import { useConnection } from "../app/devState";

/**
 * The status pill (design-system.md §7, SCREENS.md §0): a 6 px outline dot and a few
 * muted words. Always non-blocking, announced politely. While AI works, the dot slowly
 * orbits in accent. A rare system problem shows in the attention colour, never red.
 * Wraps to two lines rather than truncating (DESIGN.md §8).
 */
export function StatusPill({ className = "", state }: { className?: string; state?: ConnectionState }) {
  const live = useConnection();
  const view = describeConnection(state ?? live);
  const colour = view.tone === "attention" ? "text-attention" : "text-ink-muted";
  return (
    <p role="status" aria-live="polite" className={`type-caption flex items-start gap-2 ${colour} ${className}`}>
      <StatusDot kind={view.dot} className="mt-[0.3rem]" />
      {view.href ? (
        <Link to={view.href} className="underline underline-offset-4">
          {view.text}
        </Link>
      ) : (
        <span>{view.text}</span>
      )}
    </p>
  );
}

/** The pill's 6 px dot: an outline, or the accent dot slowly orbiting while AI works. */
export function StatusDot({ kind, className = "" }: { kind: "outline" | "orbit"; className?: string }) {
  return (
    <span aria-hidden="true" className={`relative inline-block size-1.5 shrink-0 ${className}`}>
      {kind === "orbit" ? (
        <span className="status-orbit absolute inset-0">
          <span className="absolute -top-0.5 left-0.5 size-1.5 rounded-full bg-accent" />
        </span>
      ) : (
        <span className="absolute inset-0 rounded-full border border-current" />
      )}
    </span>
  );
}
