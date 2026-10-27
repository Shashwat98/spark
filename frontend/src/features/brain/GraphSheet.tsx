/**
 * The Brain's bottom sheet on phones and tablets (SCREENS §4.8): over the graph, above the
 * tab bar, with three snap points: Peek (~120 px: type and title), Default (~326 px: the
 * top suggestion or the first linked rows) and Full (90%: everything). Drag the handle, or
 * tap it to cycle. Not modal: the graph stays usable around it, and panning the graph
 * drops it to Peek.
 */

import { type ReactNode, type PointerEvent as ReactPointerEvent, useRef, useState } from "react";

import { ORDER, type Snap, nearestSnap, snapHeight } from "./logic";

const NAMES: Record<Snap, string> = { peek: "small", default: "half open", full: "full" };

interface GraphSheetProps {
  snap: Snap;
  room: number;
  onSnap: (snap: Snap) => void;
  label: string;
  children: ReactNode;
}

export function GraphSheet({ snap, room, onSnap, label, children }: GraphSheetProps) {
  const [drag, setDrag] = useState<number | null>(null);
  const start = useRef<{ y: number; h: number; moved: boolean } | null>(null);
  const height = drag ?? snapHeight(snap, room);

  const down = (e: ReactPointerEvent<HTMLButtonElement>) => {
    start.current = { y: e.clientY, h: snapHeight(snap, room), moved: false };
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };
  const move = (e: ReactPointerEvent<HTMLButtonElement>) => {
    const s = start.current;
    if (!s) return;
    const dy = s.y - e.clientY;
    if (Math.abs(dy) > 4) s.moved = true;
    if (s.moved) setDrag(Math.max(snapHeight("peek", room) * 0.8, Math.min(room, s.h + dy)));
  };
  const up = () => {
    const s = start.current;
    start.current = null;
    if (s?.moved && drag !== null) onSnap(nearestSnap(drag, room));
    setDrag(null);
  };
  const cycle = () => {
    if (start.current?.moved) return;
    onSnap(ORDER[(ORDER.indexOf(snap) + 1) % ORDER.length]!);
  };

  return (
    <section
      aria-label={label}
      className="graph-sheet fixed inset-x-0 z-10 flex flex-col rounded-t-l bg-surface-solid shadow-e1 lg:hidden"
      style={{
        bottom: "calc(62px + var(--dock-extra, 0px) + env(safe-area-inset-bottom))",
        height,
        transition: drag === null ? "height var(--dur-move) var(--ease)" : "none",
      }}
    >
      <button
        type="button"
        className="flex h-6 w-full shrink-0 touch-none items-center justify-center pt-2"
        aria-label={`Sheet ${NAMES[snap]}. Tap to change its size.`}
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={up}
        onPointerCancel={up}
        onClick={cycle}
      >
        <span className="h-1 w-9 rounded-full bg-line-strong" />
      </button>
      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-gutter pb-5 pt-2">{children}</div>
    </section>
  );
}
