/**
 * Small, pure helpers for the history charts (kept apart from the components so they can
 * be tested and so component files only export components).
 */

import { useEffect, useRef, useState } from "react";

import { type DayKey, startOfDay } from "../../lib/dates";

/** 1, 2, 2.5 or 5 × 10ⁿ: the "nice" step at or above `raw`. */
export function niceStep(raw: number): number {
  if (!(raw > 0)) return 1;
  const power = 10 ** Math.floor(Math.log10(raw));
  const fraction = raw / power;
  const nice = fraction <= 1 ? 1 : fraction <= 2 ? 2 : fraction <= 2.5 ? 2.5 : fraction <= 5 ? 5 : 10;
  return nice * power;
}

/**
 * The y range for a line: three gridlines (SCREENS §8.3) at round values that hold every
 * value and the target. A flat series gets a band around it rather than a zero range.
 */
export function yScale(values: number[], fixed?: { min: number; max: number }): { lo: number; hi: number; ticks: number[] } {
  if (fixed) return { lo: fixed.min, hi: fixed.max, ticks: [fixed.min, (fixed.min + fixed.max) / 2, fixed.max] };
  let min = Math.min(...values);
  let max = Math.max(...values);
  if (!Number.isFinite(min)) [min, max] = [0, 1];
  if (min === max) [min, max] = [min - 1, max + 1];
  // The smallest round step whose two intervals, from a multiple of it, hold the data.
  const power = 10 ** Math.floor(Math.log10((max - min) / 2));
  for (const k of [0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 10, 15, 20]) {
    const step = k * power;
    const lo = Math.floor(min / step) * step;
    if (lo + 2 * step >= max) return { lo, hi: lo + 2 * step, ticks: [lo, lo + step, lo + 2 * step] };
  }
  const step = niceStep((max - min) / 2);
  const lo = Math.floor(min / step) * step;
  return { lo, hi: lo + 4 * step, ticks: [lo, lo + 2 * step, lo + 4 * step] };
}

const short = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });
const long = new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short" });

/** "22 Sep" for axis labels. */
export const shortDate = (day: DayKey) => short.format(startOfDay(day));
/** "Tue 14 Oct" for tooltips and the table. */
export const longDate = (day: DayKey) => long.format(startOfDay(day));

/** An element's content width, kept up to date. */
export function useWidth<T extends HTMLElement>(): [React.RefObject<T | null>, number] {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry!.contentRect.width)));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
}
