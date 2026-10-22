/**
 * Today's path (SCREENS.md §2.3, design-system.md §7): tasks as points on a thin vertical
 * line. Tap the point to complete it: it fills with ink, the text mutes, the row stays in
 * place, and the toast offers Undo. No strikethrough, no celebration. Earlier one-off tasks
 * sit under a muted "Still open"; at most one upcoming repeating task closes the list.
 */

import { type ReactNode, useState } from "react";

import { Icon } from "../../components/icons";
import type { DayKey } from "../../lib/dates";
import { showToast } from "../../lib/toast";
import { type PathItem, type TodayView, completeTask, reopenTask } from "./data";
import { MAX_VISIBLE, upcomingLabel } from "./helpers";

function TaskRow({ item, day, onCompleted }: { item: PathItem; day: DayKey; onCompleted: (item: PathItem) => void }) {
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
      <span className="min-w-0 flex-1 py-1.5 pl-1.5">
        <span className={`type-body block ${done ? "text-ink-muted" : ""}`}>{task.title}</span>
        {task.area_id && item.areaName && <span className="type-caption block">{item.areaName}</span>}
      </span>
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
  const rows = [...view.path.map((item) => ({ item, open: false })), ...view.stillOpen.map((item) => ({ item, open: true }))];
  if (rows.length === 0 && !view.upcoming) return null; // §2.6: no "No tasks!" copy.

  const visible = expanded ? rows : rows.slice(0, MAX_VISIBLE);
  const hidden = rows.length - visible.length;
  const firstOpen = visible.findIndex((r) => r.open);

  return (
    <section aria-label="Today’s path" className="relative">
      <span aria-hidden="true" className="absolute bottom-3 left-[21.5px] top-3 w-px bg-line" />
      <ul>
        {visible.map(({ item }, i) => (
          <PathEntry key={`${item.task.id}-${item.occurrence ?? ""}`} caption={i === firstOpen}>
            <TaskRow item={item} day={view.day} onCompleted={onCompleted} />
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
    </section>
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
