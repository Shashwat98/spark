/**
 * Today's path (SCREENS.md §2.3, design-system.md §7): tasks as points on a thin vertical
 * line. Tap an open task's text for its day, time and length (P3-12). Tap the point to complete it: it fills with ink, the text mutes, the row stays in
 * place, and the toast offers Undo. No strikethrough, no celebration. Earlier one-off tasks
 * sit under a muted "Still open"; at most one upcoming repeating task closes the list.
 *
 * Calendar events (P3-11) sit among the timed tasks in time order: quiet, read only, with no
 * point to tap. All-day events are one line at the top.
 */

import { type ReactNode, useState } from "react";

import { Icon } from "../../components/icons";
import type { DayKey } from "../../lib/dates";
import { showToast } from "../../lib/toast";
import type { Task } from "../../lib/types";
import { type PathItem, type TodayView, completeTask, reopenTask } from "./data";
import type { DayEvent } from "../../lib/calendarDay";
import { MAX_VISIBLE, type PathEntry as Entry, hasPath, pathEntries, taskCaption, upcomingLabel } from "./helpers";
import { TaskSheet } from "./TaskSheet";

interface TaskRowProps {
  item: PathItem;
  day: DayKey;
  onCompleted: (item: PathItem) => void;
  onOpen: (task: Task) => void;
}

function TaskRow({ item, day, onCompleted, onOpen }: TaskRowProps) {
  const { task, done } = item;
  const toggle = async () => {
    if (done) {
      await reopenTask(item);
      return;
    }
    const undo = await completeTask(item, day);
    onCompleted(item);
    showToast("Done", () => void undo());
  };
  const words = (
    <>
      <span className={`type-body block ${done ? "text-ink-muted" : ""}`}>{task.title}</span>
      {(task.start_time || (task.area_id && item.areaName)) && (
        <span className="type-caption block">{taskCaption(item)}</span>
      )}
    </>
  );
  return (
    <li className="flex min-h-[52px] items-center">
      <button
        type="button"
        aria-pressed={done}
        aria-label={done ? `${task.title}, done. Mark as not done` : `Complete ${task.title}`}
        onClick={() => void toggle()}
        className="relative z-10 flex size-tap shrink-0 items-center justify-center rounded-full"
      >
        <span
          aria-hidden="true"
          className={
            "flex size-[18px] items-center justify-center rounded-full border border-ink " +
            "transition-colors duration-[var(--dur-quick)] ease-calm " +
            (done ? "bg-ink text-on-ink" : "bg-paper")
          }
        >
          {done && <Icon name="check" size={13} strokeWidth={2} />}
        </span>
      </button>
      {done ? (
        <span className="min-w-0 flex-1 py-1.5 pl-1.5">{words}</span>
      ) : (
        <button
          type="button"
          aria-haspopup="dialog"
          onClick={() => onOpen(task)}
          className="min-h-tap min-w-0 flex-1 rounded-m py-1.5 pl-1.5 text-left"
        >
          {words}
        </button>
      )}
    </li>
  );
}

interface TaskPathProps {
  view: TodayView;
  today: DayKey;
  onCompleted: (item: PathItem) => void;
}

export function TaskPath({ view, today, onCompleted }: TaskPathProps) {
  const [expanded, setExpanded] = useState(false);
  const [editing, setEditing] = useState<Task | null>(null);
  const rows = pathEntries(view);
  if (!hasPath(view)) return null; // §2.6: no "No tasks!" copy.

  const visible = expanded ? rows : rows.slice(0, MAX_VISIBLE);
  const hidden = rows.length - visible.length;
  const firstOpen = visible.findIndex((r) => r.kind === "task" && r.open);

  return (
    <section aria-label="Today’s path" className="relative">
      <span aria-hidden="true" className="absolute bottom-3 left-[21.5px] top-3 w-px bg-line" />
      {view.calendar.allDay.length > 0 && (
        <p className="type-meta relative flex min-h-tap items-center">
          <span aria-hidden="true" className="flex w-tap shrink-0 justify-center">
            <span className="size-2 rounded-[2px] bg-line-strong" />
          </span>
          <span className="min-w-0 pl-1.5">All day · {view.calendar.allDay.join(" · ")}</span>
        </p>
      )}
      <ul>
        {visible.map((entry, i) => (
          <PathEntry key={keyOf(entry)} caption={i === firstOpen}>
            {entry.kind === "task" ? (
              <TaskRow item={entry.item} day={view.day} onCompleted={onCompleted} onOpen={setEditing} />
            ) : (
              <EventRow event={entry.event} />
            )}
          </PathEntry>
        ))}
      </ul>
      {hidden > 0 && (
        <button
          type="button"
          onClick={() => setExpanded(true)}
          className="type-meta relative ml-[50px] min-h-tap underline underline-offset-4"
        >
          +{hidden} more
        </button>
      )}
      {view.upcoming && (
        <p className="type-meta relative flex min-h-tap items-center">
          <span aria-hidden="true" className="flex w-tap shrink-0 justify-center">
            <span className="size-2 rounded-full bg-ink-muted" />
          </span>
          <span className="pl-1.5">{upcomingLabel(view.upcoming, today)}</span>
        </p>
      )}
      {editing && <TaskSheet task={editing} onClose={() => setEditing(null)} />}
    </section>
  );
}

const keyOf = (entry: Entry) =>
  entry.kind === "task" ? `${entry.item.task.id}-${entry.item.occurrence ?? ""}` : `event-${entry.event.id}`;

/** A calendar event: read only, no point to tap (P3-11, D-097). */
function EventRow({ event }: { event: DayEvent }) {
  return (
    <li className="flex min-h-[52px] items-center">
      <span aria-hidden="true" className="relative z-10 flex size-tap shrink-0 items-center justify-center">
        <span className="size-2 rounded-[2px] bg-line-strong" />
      </span>
      <span className="min-w-0 flex-1 py-1.5 pl-1.5">
        <span className="type-body block text-ink-muted">{event.title}</span>
        <span className="type-caption block">{event.label}</span>
      </span>
    </li>
  );
}

function PathEntry({ caption, children }: { caption: boolean; children: ReactNode }) {
  if (!caption) return children;
  return (
    <>
      <li className="type-caption relative pb-0.5 pl-[50px] pt-3">
        Still open
      </li>
      {children}
    </>
  );
}
