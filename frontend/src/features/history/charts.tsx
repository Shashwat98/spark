/**
 * Metric history charts (SCREENS.md §8.3): one series, ink only, so no legend; the title
 * names it. "Not logged" is a gap or a dotted outline, never a colour or a mark of failure.
 * Lines get a crosshair and a tooltip; calendar cells are their own hit targets (§8.4).
 * The table view (HistoryTable) is the accessible equivalent of every chart.
 */

import { type KeyboardEvent, type ReactNode, useState } from "react";

import { Moon } from "../../components/MoonScale";
import { type DayKey, isoWeekday } from "../../lib/dates";
import { formatValue } from "../../lib/format";
import { longDate, shortDate, useWidth, yScale } from "./scale";

export interface ChartDay {
  day: DayKey;
  /** The plotted number, already in display units (minutes for durations), or null. */
  value: number | null;
}

// ---------------------------------------------------------------- tooltip

export function Tooltip({ left, top, children }: { left: number; top: number; children: ReactNode }) {
  return (
    <div
      role="status"
      className="pointer-events-none absolute z-10 w-40 rounded-m bg-surface-solid px-3 py-2 shadow-e1"
      style={{ left, top }}
    >
      {children}
    </div>
  );
}

// ---------------------------------------------------------------- line

const H = 180;
const PAD = { left: 40, right: 12, top: 14, bottom: 24 };

interface LineChartProps {
  days: ChartDay[];
  /** A dashed reference line, e.g. { value: 7.5, label: "aim 7½" }. Never pass/fail. */
  target?: { value: number; label: string } | null;
  /** Fixed y range (the 1–5 scale). */
  fixed?: { min: number; max: number };
  formatTick?: (n: number) => string;
  /** 2 px for 30 days, 1.5 px for 90 (§8.3). */
  strokeWidth: number;
  label: string;
  tooltip: (day: DayKey) => ReactNode;
}

export function LineChart({ days, target, fixed, formatTick = formatValue, strokeWidth, label, tooltip }: LineChartProps) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [active, setActive] = useState<number | null>(null);
  const values = days.map((d) => d.value).filter((v): v is number => v !== null);
  const { lo, hi, ticks } = yScale(target ? [...values, target.value] : values, fixed);
  const W = Math.max(width, 200);
  const step = (W - PAD.left - PAD.right) / Math.max(1, days.length - 1);
  const x = (i: number) => PAD.left + i * step;
  const y = (v: number) => PAD.top + (1 - (v - lo) / (hi - lo || 1)) * (H - PAD.top - PAD.bottom);

  // Missing days break the line; never interpolate (§8.3).
  const runs: { i: number; v: number }[][] = [];
  days.forEach((d, i) => {
    if (d.value === null) return;
    const last = runs.at(-1);
    if (last && last.at(-1)!.i === i - 1) last.push({ i, v: d.value });
    else runs.push([{ i, v: d.value }]);
  });

  const pick = (clientX: number, rect: DOMRect) =>
    setActive(Math.min(days.length - 1, Math.max(0, Math.round((clientX - rect.left - PAD.left) / step))));
  const lastLogged = () => [...days.keys()].reverse().find((i) => days[i]!.value !== null) ?? days.length - 1;
  const onKey = (e: KeyboardEvent) => {
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      const from = active ?? lastLogged();
      setActive(Math.min(days.length - 1, Math.max(0, from + (e.key === "ArrowLeft" ? -1 : 1))));
    } else if (e.key === "Escape") setActive(null);
  };
  const mid = Math.floor((days.length - 1) / 2);

  return (
    <div ref={ref} className="relative">
      <svg
        width={W}
        height={H}
        role="img"
        aria-label={label}
        tabIndex={0}
        className="block touch-pan-y rounded-s"
        onPointerMove={(e) => pick(e.clientX, e.currentTarget.getBoundingClientRect())}
        onPointerDown={(e) => pick(e.clientX, e.currentTarget.getBoundingClientRect())}
        onPointerLeave={(e) => e.pointerType === "mouse" && setActive(null)}
        onKeyDown={onKey}
        onBlur={() => setActive(null)}
      >
        {ticks.map((t) => (
          <g key={t}>
            <line x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} stroke="var(--line)" strokeWidth={1} />
            <text x={PAD.left - 8} y={y(t) + 4} textAnchor="end" fill="var(--ink-muted)" fontSize={12} className="font-ui tabular-nums">
              {formatTick(t)}
            </text>
          </g>
        ))}
        {target && (
          <line
            x1={PAD.left}
            x2={W - PAD.right}
            y1={y(target.value)}
            y2={y(target.value)}
            stroke="var(--ink-muted)"
            strokeWidth={1}
            strokeDasharray="4 4"
          />
        )}
        {runs.map((run) =>
          run.length === 1 ? (
            <circle key={run[0]!.i} cx={x(run[0]!.i)} cy={y(run[0]!.v)} r={2.5} fill="var(--ink)" />
          ) : (
            <polyline
              key={run[0]!.i}
              points={run.map((p) => `${x(p.i)},${y(p.v)}`).join(" ")}
              fill="none"
              stroke="var(--ink)"
              strokeWidth={strokeWidth}
              strokeLinejoin="round"
              strokeLinecap="round"
            />
          ),
        )}
        {/* The aim's label goes over the line, with a halo in the panel's colour so it stays readable. */}
        {target && (
          <text
            x={W - PAD.right}
            y={y(target.value) - 5}
            textAnchor="end"
            fill="var(--ink-muted)"
            stroke="var(--surface-solid)"
            strokeWidth={3}
            strokeLinejoin="round"
            paintOrder="stroke"
            fontSize={12}
            className="font-ui"
          >
            {target.label}
          </text>
        )}
        {[0, mid, days.length - 1].map((i, n) => (
          <text
            key={i}
            x={x(i)}
            y={H - 6}
            textAnchor={n === 0 ? "start" : n === 1 ? "middle" : "end"}
            fill="var(--ink-muted)"
            fontSize={12}
            className="font-ui"
          >
            {shortDate(days[i]!.day)}
          </text>
        ))}
        {active !== null && (
          <g aria-hidden="true">
            <line x1={x(active)} x2={x(active)} y1={PAD.top} y2={H - PAD.bottom} stroke="var(--ink-muted)" strokeWidth={1} />
            {days[active]!.value !== null && (
              <circle cx={x(active)} cy={y(days[active]!.value!)} r={4} fill="var(--ink)" stroke="var(--surface-solid)" strokeWidth={2} />
            )}
          </g>
        )}
      </svg>
      {active !== null && (
        <Tooltip left={Math.min(Math.max(0, x(active) - 80), W - 160)} top={-8}>
          {tooltip(days[active]!.day)}
        </Tooltip>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- calendars (moon phases, yes / no)

const LETTERS = ["M", "T", "W", "T", "F", "S", "S"];

interface CalendarProps {
  days: ChartDay[];
  kind: "moon" | "dot";
  label: string;
  describe: (day: ChartDay) => string;
  tooltip: (day: DayKey) => ReactNode;
}

/** Rows of 7, Monday first, the range's first week padded with blanks (§8.3). */
export function Calendar({ days, kind, label, describe, tooltip }: CalendarProps) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [active, setActive] = useState<number | null>(null);
  const blanks = days.length ? isoWeekday(days[0]!.day) - 1 : 0;
  const cell = Math.max(36, Math.min(56, width / 7));
  const at = (i: number) => ({ col: (i + blanks) % 7, row: Math.floor((i + blanks) / 7) });

  return (
    <div ref={ref} className="relative">
      <div className="grid grid-cols-7 text-center" aria-hidden="true">
        {LETTERS.map((l, i) => (
          <span key={i} className="type-caption">
            {l}
          </span>
        ))}
      </div>
      <div role="group" aria-label={label} className="mt-1 grid grid-cols-7">
        {Array.from({ length: blanks }, (_, i) => (
          <span key={`blank-${i}`} />
        ))}
        {days.map((d, i) => (
          <button
            key={d.day}
            type="button"
            aria-label={describe(d)}
            onPointerEnter={(e) => e.pointerType === "mouse" && setActive(i)}
            onPointerLeave={(e) => e.pointerType === "mouse" && setActive(null)}
            onClick={() => setActive(active === i ? null : i)}
            onFocus={() => setActive(i)}
            onBlur={() => setActive(null)}
            className="flex min-h-tap items-center justify-center rounded-full text-ink"
          >
            <Mark kind={kind} value={d.value} />
          </button>
        ))}
      </div>
      {active !== null && (
        <Tooltip
          left={Math.min(Math.max(0, at(active).col * cell + cell / 2 - 80), Math.max(0, width - 160))}
          top={20 + (at(active).row + 1) * 44 + 4}
        >
          {tooltip(days[active]!.day)}
        </Tooltip>
      )}
    </div>
  );
}

function Mark({ kind, value }: { kind: "moon" | "dot"; value: number | null }) {
  if (value === null) {
    // Not logged: a neutral dotted outline.
    return (
      <svg width={22} height={22} viewBox="0 0 24 24" aria-hidden="true">
        <circle cx={12} cy={12} r={9} fill="none" stroke="var(--ink-muted)" strokeWidth={1.2} strokeDasharray="1.5 3" strokeLinecap="round" />
      </svg>
    );
  }
  if (kind === "moon") return <Moon phase={Math.min(5, Math.max(1, Math.round(value))) as 1 | 2 | 3 | 4 | 5} />;
  return (
    <svg width={22} height={22} viewBox="0 0 24 24" aria-hidden="true">
      <circle cx={12} cy={12} r={8} fill={value === 1 ? "var(--ink)" : "none"} stroke="var(--ink)" strokeWidth={1.5} />
    </svg>
  );
}

// ---------------------------------------------------------------- choice bars

export function ChoiceBars({ counts, label }: { counts: { choice: string; count: number }[]; label: string }) {
  const max = Math.max(1, ...counts.map((c) => c.count));
  return (
    <ul aria-label={label} className="space-y-3">
      {counts.map(({ choice, count }) => (
        <li key={choice} className="flex items-center gap-3">
          <span className="type-body-s w-[35%] shrink-0 truncate">{choice}</span>
          <span className="h-2 flex-1" aria-hidden="true">
            {count > 0 && <span className="block h-2 rounded-full bg-ink" style={{ width: `${(count / max) * 100}%` }} />}
          </span>
          <span className="type-body-s w-8 shrink-0 text-right tabular-nums">{count}</span>
        </li>
      ))}
    </ul>
  );
}

// ---------------------------------------------------------------- text

export function TextList({ entries }: { entries: { day: DayKey; text: string }[] }) {
  return (
    <ul className="divide-y divide-line">
      {entries.map((e) => (
        <li key={e.day} className="py-3 first:pt-0 last:pb-0">
          <p className="type-caption">{longDate(e.day)}</p>
          <p className="type-body mt-0.5 whitespace-pre-wrap break-words">{e.text}</p>
        </li>
      ))}
    </ul>
  );
}
