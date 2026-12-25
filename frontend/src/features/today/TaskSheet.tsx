/**
 * A task's day, time and length (P3-12, D-098h; composed, flagged in DESIGN_REVIEW). Opened by
 * tapping an open task's text on Today. SCREENS §2.3 leaves the full task detail for later,
 * so this is only what the calendar needs. A repeating task's days stay as they are.
 */

import { useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { TextField } from "../../components/Input";
import { Sheet } from "../../components/Sheet";
import { Stepper } from "../../components/Stepper";
import { TimeField } from "../../components/TimeField";
import { repeatLabel } from "../../lib/recurrence";
import { showToast } from "../../lib/toast";
import type { Task } from "../../lib/types";
import { DEFAULT_MINUTES, changesOf, draftOf, saveTask, startTime } from "./taskEdit";

export function TaskSheet({ task, onClose }: { task: Task; onClose: () => void }) {
  const offline = useConnection().laptopReachable === false;
  const [draft, setDraft] = useState(() => draftOf(task));
  const changes = changesOf(task, draft);
  const ready = changes !== null && Object.keys(changes).length > 0;

  const save = async () => {
    if (!ready) return;
    const undo = await saveTask(task, changes);
    onClose();
    showToast("Saved", () => void undo());
  };

  return (
    <Sheet
      open
      onClose={onClose}
      title={task.title}
      onKeyDown={(event) => {
        if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
          event.preventDefault();
          void save();
        }
      }}
      footer={
        <>
          <p className="type-caption min-w-0 flex-1">
            {offline ? "Saves on this phone · syncs later" : "Saved on this phone first"}
          </p>
          <Button variant="primary" disabled={!ready} onClick={() => void save()}>
            Save
          </Button>
        </>
      }
    >
      <div className="flex flex-col gap-5">
        {task.rrule ? (
          <p className="type-body-s text-ink-muted">{repeatLabel(task.rrule)}. Its time is the same each day.</p>
        ) : (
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
      </div>
    </Sheet>
  );
}
