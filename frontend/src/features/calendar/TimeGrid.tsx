/**
 * The days as a time grid (P3-14, D-109): hours down the side, a column a day, the all-day row
 * at the top, the free window lightly shaded and "now" as a blue line. The whole day scrolls,
 * opening at now.
 *
 * Only Spark's own open tasks can be moved (Google's events are read only):
 * - with a mouse or pen, drag a block to move it, or its bottom edge to change its length;
 * - with the keyboard, the arrow keys move the focused block (15 minutes, or a day), Shift with
 *   up or down changes its length, Enter keeps it and Escape puts it back;
 * - a tap or click opens its sheet, which is how it's moved on the phone (a drag there scrolls).
 * An empty place, tapped, adds a task at that half hour.
 */

import { type CSSProperties, type KeyboardEvent, type PointerEvent, useEffect, useId, useLayoutEffect, useRef, useState } from "react";

import { type Block, type GridDay, type Place, SHORTEST, clockAt, movedBy, resizedBy, samePlace, slotAt, spanLabel } from "../../lib/calendarGrid";
import { colourVar } from "../../lib/colours";
import { type DayKey, addDays, startOfDay } from "../../lib/dates";

const HOUR = 56;
const HOURS = Array.from({ length: 24 }, (_, h) => h);
const px = (minutes: number) => (minutes / 60) * HOUR;

const weekdayShort = new Intl.DateTimeFormat("en-GB", { weekday: "short" });
const dayLong = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long" });

interface TimeGridProps {
  days: GridDay[];
  now: Date;
  today: DayKey;
  /** Seven narrow columns on a phone: titles only. */
  narrow?: boolean;
  /** Day names above the columns (the phone's one day has its strip instead). */
  heads?: boolean;
  onOpen: (block: Block) => void;
  onPlace: (block: Block, place: Place) => void;
  onAdd: (day: DayKey, time: string) => void;
  /** A day's name tapped (the phone's week goes to that day). */
  onDay?: (day: DayKey) => void;
}

interface Move {
  block: Block;
  from: Place;
  to: Place;
}

const placeOf = (block: Block, day: DayKey): Place => ({ day, from: block.from, minutes: block.to - block.from });
const movable = (block: Block) => block.kind === "task" && !block.done;

export function TimeGrid({ days, now, today, narrow = false, heads = true, onOpen, onPlace, onAdd, onDay }: TimeGridProps) {
  const scroller = useRef<HTMLDivElement>(null);
  const columns = useRef<HTMLDivElement>(null);
  const [move, setMove] = useState<Move | null>(null);
  const hint = useId();
  const nowMinutes = now.getHours() * 60 + now.getMinutes();

  // Open at now, a little below the top; a plan's preview opens at its first slot.
  const first = days.flatMap((d) => d.blocks).filter((b) => b.kind === "proposal").sort((a, b) => a.from - b.from)[0];
  const start = useRef(first ? first.from - 60 : nowMinutes - 90);
  useLayoutEffect(() => {
    scroller.current?.scrollTo({ top: Math.max(0, px(start.current)) });
  }, []);

  /** The day under a pointer, by column. */
  const dayAt = (x: number): DayKey => {
    const box = columns.current!.getBoundingClientRect();
    const n = Math.floor(((x - box.left) / box.width) * days.length);
    return days[Math.min(Math.max(n, 0), days.length - 1)]!.day;
  };

  // A block that changed day is drawn in another column: the keyboard goes with it.
  const kept = useRef<string | null>(null);
  useEffect(() => {
    if (!kept.current || document.activeElement !== document.body) return;
    scroller.current?.querySelector<HTMLElement>(`[data-block="${kept.current}"]`)?.focus();
    kept.current = null;
  }, [days]);

  const finish = (done: Move | null) => {
    setMove(null);
    kept.current = done?.block.key ?? null;
    if (done && !samePlace(done.from, done.to)) onPlace(done.block, done.to);
  };

  const allDay = days.some((d) => d.allDay.length > 0);
  const gutter = narrow ? "w-[30px]" : "w-11";

  return (
    <div ref={scroller} className="relative min-h-0 flex-1 overflow-y-auto overscroll-contain">
      <p id={hint} className="sr-only">
        Arrow keys move it, Shift with up or down changes its length, Enter keeps it, Escape puts it back.
      </p>
      <p className="sr-only" role="status">
        {move && `${dayLong.format(startOfDay(move.to.day))}, ${spanLabel(move.to.from, move.to.minutes)}`}
      </p>

      {(heads || allDay) && (
        <div className="sticky top-0 z-20 flex border-b border-line bg-paper">
          <div className={`${gutter} shrink-0`} />
          <div className="grid min-w-0 flex-1" style={{ gridTemplateColumns: `repeat(${days.length}, minmax(0, 1fr))` }}>
            {days.map((d) => (
              <div key={d.day} className="min-w-0 border-l border-line px-0.5 pb-1">
                {heads && <DayName day={d.day} today={d.day === today} narrow={narrow} onDay={onDay} />}
                {d.allDay.length > 0 && (
                  <ul aria-label={`All day, ${dayLong.format(startOfDay(d.day))}`} className="flex flex-col gap-0.5">
                    {d.allDay.map((e) => (
                      <li
                        key={e.id}
                        title={e.title}
                        className="cal-block cal-block--event type-tab truncate px-1.5 py-1 text-ink"
                        style={{ "--c": colourVar(e.colour) } as CSSProperties}
                      >
                        {e.title}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="flex" style={{ height: HOUR * 24 }}>
        <div aria-hidden="true" className={`${gutter} relative shrink-0`}>
          {HOURS.slice(1).map((h) => (
            <span key={h} className="type-tab absolute right-1.5 -translate-y-1/2 tabular-nums text-ink-muted" style={{ top: px(h * 60) }}>
              {narrow ? h : `${String(h).padStart(2, "0")}:00`}
            </span>
          ))}
        </div>
        <div
          ref={columns}
          className="grid min-w-0 flex-1"
          style={{ gridTemplateColumns: `repeat(${days.length}, minmax(0, 1fr))` }}
        >
          {days.map((d) => (
            <section key={d.day} aria-label={dayLong.format(startOfDay(d.day))} className="relative min-w-0 border-l border-line">
              {d.free && (
                <div
                  aria-hidden="true"
                  className="absolute inset-x-0 bg-surface"
                  style={{ top: px(d.free.from), height: px(d.free.to - d.free.from) }}
                />
              )}
              {HOURS.slice(1).map((h) => (
                <div key={h} aria-hidden="true" className="absolute inset-x-0 h-px bg-line" style={{ top: px(h * 60) }} />
              ))}
              {/* An empty place adds a task there; from the keyboard, Capture (N) does the same. */}
              <div
                aria-hidden="true"
                className="absolute inset-0"
                onClick={(e) => {
                  const top = e.currentTarget.getBoundingClientRect().top;
                  onAdd(d.day, clockAt(slotAt(((e.clientY - top) / HOUR) * 60)));
                }}
              />
              <ul>
                {d.blocks.map((block) => (
                  <BlockItem
                    key={block.key}
                    block={block}
                    day={d.day}
                    days={days}
                    narrow={narrow}
                    hint={hint}
                    move={move?.block.key === block.key && move.from.day === d.day ? move : null}
                    setMove={setMove}
                    finish={finish}
                    dayAt={dayAt}
                    onOpen={onOpen}
                  />
                ))}
              </ul>
              {move && move.to.day === d.day && !samePlace(move.from, move.to) && (
                <div
                  aria-hidden="true"
                  className="cal-block pointer-events-none absolute inset-x-[3px] z-10 pl-2.5 pr-1 pt-1 outline outline-1 outline-ink"
                  style={{ "--c": colourVar(move.block.colour), top: px(move.to.from), height: px(Math.max(move.to.minutes, SHORTEST)) } as CSSProperties}
                >
                  <BlockWords block={after(move)} narrow={narrow} height={px(move.to.minutes)} />
                </div>
              )}
              {d.day === today && (
                <div aria-hidden="true" className="pointer-events-none absolute inset-x-0 z-10 h-0.5 bg-accent" style={{ top: px(nowMinutes) - 1 }}>
                  <span className="absolute -left-1 -top-[3px] size-2 rounded-full bg-accent" />
                </div>
              )}
            </section>
          ))}
        </div>
      </div>
    </div>
  );
}

/** The block as it would be after the move, for its words. */
const after = ({ block, to }: Move): Block => ({ ...block, from: to.from, to: to.from + to.minutes, label: spanLabel(to.from, to.minutes) });

function DayName({ day, today, narrow, onDay }: { day: DayKey; today: boolean; narrow: boolean; onDay?: (day: DayKey) => void }) {
  const date = startOfDay(day);
  const words = (
    <>
      <span className="type-tab text-ink-muted">{narrow ? weekdayShort.format(date).slice(0, 1) : weekdayShort.format(date)}</span>
      <span
        className={`type-body-s flex h-7 min-w-7 items-center justify-center rounded-full px-1 tabular-nums ${today ? "bg-ink font-semibold text-on-ink" : ""}`}
      >
        {date.getDate()}
      </span>
    </>
  );
  const look = `flex min-h-tap w-full items-center justify-center py-1 ${narrow ? "flex-col" : "gap-1.5"}`;
  if (!onDay) {
    return (
      <p className={look} aria-label={dayLong.format(date)} aria-current={today ? "date" : undefined}>
        {words}
      </p>
    );
  }
  return (
    <button type="button" className={look} aria-label={dayLong.format(date)} aria-current={today ? "date" : undefined} onClick={() => onDay(day)}>
      {words}
    </button>
  );
}

/** A block's words by its height: one line, then two with the goal, then the whole time too. */
function BlockWords({ block, narrow, height }: { block: Block; narrow: boolean; height: number }) {
  const ink = block.done ? "text-ink-muted" : "text-ink";
  // Clipped, not broken: a squeezed column shows a word's start rather than a letter a line.
  if (narrow) return <span className={`type-tab block ${ink}`}>{block.title}</span>;
  const title = <span className={`type-caption truncate font-semibold ${block.done ? "" : "!text-ink"}`}>{block.title}</span>;
  const start = block.label.split("–")[0];
  const more = block.done ? "done" : block.goal;
  if (height < 40) {
    return (
      <span className="flex w-full min-w-0 items-baseline gap-1.5">
        {title}
        <span className={`type-tab shrink-0 ${ink}`}>{start}</span>
      </span>
    );
  }
  if (height < 70) {
    return (
      <span className="flex w-full min-w-0 flex-col">
        {title}
        <span className={`type-tab truncate ${ink}`}>{more ? `${start} · ${more}` : block.label}</span>
      </span>
    );
  }
  return (
    <span className="flex w-full min-w-0 flex-col">
      {title}
      <span className={`type-tab ${ink}`}>{block.label}</span>
      {more && <span className={`type-tab ${ink}`}>{more}</span>}
    </span>
  );
}

interface BlockItemProps {
  block: Block;
  day: DayKey;
  days: GridDay[];
  narrow: boolean;
  hint: string;
  move: Move | null;
  setMove: (move: Move | null) => void;
  finish: (move: Move | null) => void;
  dayAt: (x: number) => DayKey;
  onOpen: (block: Block) => void;
}

function BlockItem({ block, day, days, narrow, hint, move, setMove, finish, dayAt, onOpen }: BlockItemProps) {
  const drag = useRef<{ x: number; y: number; resize: boolean; moved: boolean } | null>(null);
  const dragged = useRef(false);
  const home = placeOf(block, day);
  const height = px(Math.max(block.to - block.from, SHORTEST));
  const style = {
    "--c": colourVar(block.colour),
    top: Math.min(px(block.from), px(24 * 60) - height),
    height,
    left: `calc(${(block.col / block.cols) * 100}% + ${narrow ? 1 : 3}px)`,
    width: `calc(${100 / block.cols}% - ${narrow ? 2 : 6}px)`,
  } as CSSProperties;
  const look =
    `cal-block absolute ${block.kind === "task" ? "" : `cal-block--${block.kind}`} ` +
    `${narrow ? (block.kind === "task" ? "pl-1.5 pr-0.5" : "px-0.5") : "pl-2.5 pr-1"} pt-1 text-left`;
  const name = [block.title, block.goal, block.label, block.kind === "proposal" ? "suggested" : null, block.done ? "done" : null].filter(Boolean).join(", ");

  // Escape during a drag puts the block back.
  const moving = move !== null;
  useEffect(() => {
    if (!moving) return;
    const onKey = (e: globalThis.KeyboardEvent) => {
      if (e.key !== "Escape") return;
      drag.current = null;
      setMove(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [moving, setMove]);

  if (!movable(block)) {
    return (
      <li className={look} style={style} title={`${block.title} · ${block.label}`}>
        <span className="sr-only">{name}</span>
        <span aria-hidden="true">
          <BlockWords block={block} narrow={narrow} height={height} />
        </span>
      </li>
    );
  }

  const onPointerDown = (e: PointerEvent<HTMLButtonElement>) => {
    dragged.current = false;
    if (e.pointerType === "touch" || e.button !== 0) return; // a finger scrolls; a tap opens the sheet
    const box = e.currentTarget.getBoundingClientRect();
    drag.current = { x: e.clientX, y: e.clientY, resize: box.bottom - e.clientY <= 8, moved: false };
    e.currentTarget.setPointerCapture(e.pointerId);
  };
  const onPointerMove = (e: PointerEvent<HTMLButtonElement>) => {
    const d = drag.current;
    if (!d) return;
    const dy = e.clientY - d.y;
    if (!d.moved && Math.abs(dy) < 4 && Math.abs(e.clientX - d.x) < 4) return;
    d.moved = dragged.current = true;
    const minutes = (dy / HOUR) * 60;
    // Up or down by less than half a step, it keeps its own minutes (a 18:05 stays 18:05).
    const steps = Math.abs(minutes) < 7.5 ? 0 : minutes;
    const to = d.resize ? resizedBy(home, steps) : movedBy(home, steps, dayAt(e.clientX));
    setMove({ block, from: home, to: d.resize && steps === 0 ? home : to });
  };
  const onPointerUp = () => {
    const d = drag.current;
    drag.current = null;
    if (d?.moved) finish(move);
  };

  const onKeyDown = (e: KeyboardEvent<HTMLButtonElement>) => {
    const at = move?.to ?? home;
    const n = days.findIndex((d) => d.day === at.day);
    let to: Place | null = null;
    if (e.key === "ArrowUp" || e.key === "ArrowDown") {
      const by = e.key === "ArrowUp" ? -15 : 15;
      to = e.shiftKey ? resizedBy(at, by) : movedBy(at, by);
    } else if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      const next = e.key === "ArrowLeft" ? n - 1 : n + 1;
      // One day on screen: the day changes all the same, and the block goes there when kept.
      to = { ...at, day: days[next]?.day ?? (days.length === 1 ? addDays(at.day, e.key === "ArrowLeft" ? -1 : 1) : at.day) };
    } else if (e.key === "Enter" && move) {
      e.preventDefault();
      finish(move);
      return;
    }
    if (!to) return;
    e.preventDefault();
    setMove({ block, from: home, to });
  };

  return (
    <li>
      <button
        type="button"
        data-block={block.key}
        aria-label={name}
        aria-describedby={hint}
        aria-haspopup="dialog"
        title={`${block.title} · ${block.label}`}
        className={`${look} flex flex-col items-stretch justify-start cursor-grab active:cursor-grabbing ${moving && !samePlace(move.from, move.to) ? "opacity-40" : ""}`}
        style={style}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={() => {
          drag.current = null;
          setMove(null);
        }}
        onKeyDown={onKeyDown}
        onBlur={() => !drag.current && moving && setMove(null)}
        onClick={() => {
          if (!dragged.current) onOpen(block);
          dragged.current = false;
        }}
      >
        <BlockWords block={block} narrow={narrow} height={height} />
        <span aria-hidden="true" className="absolute inset-x-0 bottom-0 h-2 cursor-ns-resize [@media(hover:none)]:hidden" />
      </button>
    </li>
  );
}
