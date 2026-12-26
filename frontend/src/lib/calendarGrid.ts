/**
 * What the calendar grid shows (P3-14, D-109, D-114), built from the device's store: Google's
 * events and Spark's timed tasks, day by day, with overlapping blocks side by side. Pure, so
 * the rules are easy to test; nothing here calls the laptop, and it works offline.
 *
 * Times are minutes from the device's midnight. A task without a time isn't on the grid (it's
 * on Today). Google's events are read only.
 */

import { type CalendarEventRow, eventsOn } from "./calendarDay";
import { type Colour, isColour } from "./colours";
import { type DayKey, addDays, isoWeekday, startOfDay } from "./dates";
import type { SyncRow } from "./db";
import type { FreeWindow } from "./goalStats";
import { type Slot, type SlotItem } from "./goalSlots";
import { type Occurrence, occurrencesOn, occursOn } from "./recurrence";
import type { Event, Task } from "./types";

export const DAY_MINUTES = 24 * 60;
export const STEP = 15;
const DEFAULT_MINUTES = 30; // D-098g
/** A shorter block is drawn this tall, so it can be read and tapped; overlaps count it so. */
export const SHORTEST = 30;

export interface Block {
  key: string;
  kind: "event" | "task" | "proposal";
  title: string;
  /** The goal's name, for a goal's task or a plan's slot. */
  goal: string | null;
  colour: Colour | null;
  from: number;
  to: number;
  /** "18:00–18:45", "Until 09:00". */
  label: string;
  done: boolean;
  /** A task's row, and which occurrence of it (null for a one-off). */
  task?: Task;
  occurrence?: Occurrence | null;
  /** Its place among the blocks it overlaps: column `col` of `cols`. */
  col: number;
  cols: number;
}

export interface GridDay {
  day: DayKey;
  allDay: { id: string; title: string; colour: Colour | null }[];
  blocks: Block[];
  /** The free window for goals on this day, in minutes. */
  free: { from: number; to: number } | null;
}

export interface GridRows {
  tasks: Task[];
  /** `task_done` events. */
  done: Event[];
  calendar: CalendarEventRow[];
  /** The goals, for their names and colours. */
  goals: SyncRow[];
  calendarColours: Record<string, Colour>;
  window: FreeWindow | null;
}

/** A plan that hasn't started, shown in the week before Start ("See it in your week"). */
export interface PlanPreview {
  goal: SyncRow;
  items: SlotItem[];
  titles: Record<string, string>;
  slots: Record<string, Slot>;
}

const pad = (n: number) => String(n).padStart(2, "0");

/** 1125 → "18:45"; past midnight it wraps: 1500 → "01:00". */
export const clockAt = (minutes: number) => `${pad(Math.floor(minutes / 60) % 24)}:${pad(minutes % 60)}`;
export const minutesOf = (clock: string) => Number(clock.slice(0, 2)) * 60 + Number(clock.slice(3, 5));
export const spanLabel = (from: number, minutes: number) => `${clockAt(from)}–${clockAt(from + minutes)}`;

const colourOf = (goal: SyncRow | undefined): Colour | null => {
  const colour = (goal?.metadata as Record<string, unknown> | null | undefined)?.colour;
  return isColour(colour) ? colour : null;
};

/** Side by side: blocks that touch in time share the width; each keeps the first free column. */
export function layOut(blocks: Block[]): Block[] {
  const sorted = [...blocks].sort((a, b) => a.from - b.from || b.to - a.to || a.key.localeCompare(b.key));
  const until = (b: Block) => Math.max(b.to, b.from + SHORTEST);
  let group: Block[] = [];
  let ends: number[] = []; // when each column is free again
  const close = () => {
    for (const b of group) b.cols = ends.length;
    group = [];
    ends = [];
  };
  for (const block of sorted) {
    if (group.length && ends.every((end) => end <= block.from)) close();
    let col = ends.findIndex((end) => end <= block.from);
    if (col < 0) col = ends.push(0) - 1;
    ends[col] = until(block);
    block.col = col;
    group.push(block);
  }
  close();
  return sorted;
}

export function buildDay(rows: GridRows, day: DayKey, preview: PlanPreview | null = null, today: DayKey = day): GridDay {
  const goals = new Map(rows.goals.map((g) => [g.id, g]));
  const done = new Set(
    rows.done.filter((e) => !e.deleted_at).map((e) => `${e.task_id}|${(e.payload?.occurrence_date as string | undefined) ?? ""}`),
  );
  const blocks: Block[] = [];
  const add = (block: Omit<Block, "col" | "cols">) => blocks.push({ ...block, col: 0, cols: 1 });

  const midnight = startOfDay(day).getTime();
  const minuteOf = (ms: number) => {
    if (ms >= startOfDay(addDays(day, 1)).getTime()) return DAY_MINUTES;
    if (ms <= midnight) return 0;
    const d = new Date(ms); // the clock's reading, so a day with a clock change still lines up
    return d.getHours() * 60 + d.getMinutes();
  };
  const events = eventsOn(rows.calendar, day);
  for (const e of events.timed) {
    const from = minuteOf(e.from);
    const colour = rows.calendarColours[e.calendar] ?? null;
    add({ key: `event-${e.id}`, kind: "event", title: e.title, goal: null, colour, from, to: Math.max(minuteOf(e.to), from), label: e.label, done: false });
  }

  const addTask = (task: Task, time: string | null | undefined, minutes: number | null, occurrence: Occurrence | null, isDone: boolean) => {
    if (!time) return;
    const goal = goals.get(task.goal_id ?? "");
    const from = minutesOf(time);
    const length = minutes || DEFAULT_MINUTES;
    add({
      key: `task-${task.id}-${occurrence?.original ?? ""}`,
      kind: "task",
      title: task.title,
      goal: goal ? String(goal.title) : null,
      colour: colourOf(goal),
      from,
      to: Math.min(from + length, DAY_MINUTES),
      label: spanLabel(from, length),
      done: isDone,
      task,
      occurrence,
    });
  };
  for (const task of rows.tasks) {
    if (task.deleted_at || task.status === "archived") continue;
    if (!task.rrule) {
      if (task.due_date === day) addTask(task, task.start_time, task.est_minutes, null, task.status === "done");
    } else if (task.status === "open") {
      for (const o of occurrencesOn(task, day)) addTask(task, o.time, o.minutes, o, done.has(`${task.id}|${o.original}`));
    }
  }

  if (preview && day >= today) {
    for (const item of preview.items) {
      const slot = preview.slots[item.id];
      if (!slot) continue;
      if (slot.rrule ? !occursOn({ rrule: slot.rrule, starts_on: today }, day) : slot.due_date !== day) continue;
      const from = minutesOf(slot.start_time);
      add({
        key: `proposal-${item.id}`,
        kind: "proposal",
        title: preview.titles[item.id] ?? "",
        goal: String(preview.goal.title),
        colour: null,
        from,
        to: Math.min(from + item.minutes, DAY_MINUTES),
        label: spanLabel(from, item.minutes),
        done: false,
      });
    }
  }

  const stretch = isoWeekday(day) >= 6 ? rows.window?.weekends : rows.window?.weekdays;
  return {
    day,
    allDay: events.allDay.map((e) => ({ id: e.id, title: e.title, colour: rows.calendarColours[e.calendar] ?? null })),
    blocks: layOut(blocks),
    free: stretch ? { from: minutesOf(stretch.start), to: minutesOf(stretch.end) } : null,
  };
}

// ---------------------------------------------------------------- moving

/** Where a block is, or would be: what dragging, resizing and the arrow keys change. */
export interface Place {
  day: DayKey;
  from: number;
  minutes: number;
}

const snap = (minutes: number) => Math.round(minutes / STEP) * STEP;
const clamp = (n: number, low: number, high: number) => Math.min(Math.max(n, low), high);

/** Moved by `minutes`, landing on a quarter hour, still starting and ending within the day. */
export function movedBy(place: Place, minutes: number, day: DayKey = place.day): Place {
  if (minutes === 0) return { ...place, day };
  const last = DAY_MINUTES - Math.min(place.minutes, DAY_MINUTES);
  return { ...place, day, from: clamp(snap(place.from + minutes), 0, Math.max(0, Math.floor(last / STEP) * STEP)) };
}

/** Its end moved by `minutes`: a quarter hour at least, and not past midnight. */
export function resizedBy(place: Place, minutes: number): Place {
  const end = clamp(snap(place.from + place.minutes + minutes), place.from + STEP, DAY_MINUTES);
  return { ...place, minutes: end - place.from };
}

export const samePlace = (a: Place, b: Place) => a.day === b.day && a.from === b.from && a.minutes === b.minutes;

/** The half hour a tap on an empty place means. */
export const slotAt = (minutes: number) => clamp(Math.floor(minutes / 30) * 30, 0, DAY_MINUTES - 30);
