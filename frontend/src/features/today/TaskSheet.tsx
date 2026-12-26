/**
 * A task's day, time and length (P3-12, D-098h; composed, flagged in DESIGN_REVIEW). Opened by
 * tapping an open task's text on Today, or its block on the calendar (P3-14). SCREENS §2.3
 * leaves the full task detail for later, so this is only what the calendar needs.
 *
 * A repeating task says whether the change is for **This one** or **Every week** (D-114), and
 * this one can be skipped, or put back as usual once it's been changed.
 */

import { useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { TextField } from "../../components/Input";
import { Sheet } from "../../components/Sheet";
import { Stepper } from "../../components/Stepper";
import { TimeField } from "../../components/TimeField";
import { type Occurrence, repeatLabel } from "../../lib/recurrence";
import { showToast } from "../../lib/toast";
import type { Task } from "../../lib/types";
import {
  type Changes,
  DEFAULT_MINUTES,
  type Scope,
  canEvery,
  changesOf,
  draftOf,
  everyLabel,
  saveTask,
  skipChanges,
  startTime,
  usualChanges,
} from "./taskEdit";

interface TaskSheetProps {
  task: Task;
  /** Which occurrence of a repeating task was tapped. */
  occurrence?: Occurrence | null;
  /** Above the title: the goal it's for. */
  caption?: string | null;
  onClose: () => void;
}

export function TaskSheet({ task, occurrence = null, caption, onClose }: TaskSheetProps) {
  const offline = useConnection().laptopReachable === false;
  const [draft, setDraft] = useState(() => draftOf(task, occurrence));
  const [scope, setScope] = useState<Scope>("one");
  const repeats = Boolean(task.rrule);
  const everyBlocked = occurrence !== null && !canEvery(task, occurrence, draft);
  const changes = changesOf(task, draft, occurrence, scope);
  const ready = changes !== null && Object.keys(changes).length > 0;
  const usual = occurrence && usualChanges(task, occurrence.original);

  const write = async (what: Changes, said: string) => {
    const undo = await saveTask(task, what);
    onClose();
    showToast(said, () => void undo());
  };
  const save = () => {
    if (ready) void write(changes, "Saved");
  };

  return (
    <Sheet
      open
      onClose={onClose}
      title={task.title}
      caption={caption}
      onKeyDown={(event) => {
        if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
          event.preventDefault();
          save();
        }
      }}
      footer={
        <>
          <p className="type-caption min-w-0 flex-1">
            {offline ? "Saves on this phone · syncs later" : "Saved on this phone first"}
          </p>
          <Button variant="primary" disabled={!ready} onClick={save}>
            Save
          </Button>
        </>
      }
    >
      <div className="flex flex-col gap-5">
        {repeats && (
          <p className="type-body-s text-ink-muted">
            {repeatLabel(task.rrule!)}.{occurrence ? "" : " Its time is the same each day."}
          </p>
        )}
        {repeats && occurrence && (
          <div>
            <ChipGroup label="Which ones to change">
              <Chip selected={scope === "one"} onClick={() => setScope("one")}>
                This one
              </Chip>
              <Chip selected={scope === "every"} disabled={everyBlocked && scope === "one"} onClick={() => setScope("every")}>
                {everyLabel(task.rrule!)}
              </Chip>
            </ChipGroup>
            {everyBlocked && <p className="type-caption mt-1.5">Only this one can go to that day.</p>}
          </div>
        )}
        {(!repeats || occurrence) && (
          <TextField
            id="task-day"
            label="Day"
            type="date"
            value={draft.day}
            onChange={(e) => setDraft({ ...draft, day: e.target.value })}
          />
        )}
        <TimeField
          id="task-time"
          label="Time (optional)"
          value={draft.time}
          onChange={(time) => setDraft({ ...draft, time })}
        />
        <div>
          <p className="type-meta mb-1.5">How long</p>
          <Stepper
            label="How long"
            value={draft.minutes}
            onChange={(minutes) => setDraft({ ...draft, minutes })}
            step={5}
            min={5}
            max={600}
            start={DEFAULT_MINUTES}
            unit="min"
          />
          {startTime(draft.time) && draft.minutes === null && (
            <p className="type-caption mt-1.5">{DEFAULT_MINUTES} min in the calendar until you set one.</p>
          )}
        </div>
        {occurrence && (
          <div className="-ml-3 flex flex-wrap gap-x-2">
            <Button variant="ghost" onClick={() => void write(skipChanges(task, occurrence.original), "Skipped this one")}>
              Skip this one
            </Button>
            {usual && (
              <Button variant="ghost" onClick={() => void write(usual, "Back as usual")}>
                Put it back as usual
              </Button>
            )}
          </div>
        )}
      </div>
    </Sheet>
  );
}
