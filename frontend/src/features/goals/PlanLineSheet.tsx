/**
 * One line of a plan that hasn't started (SCREENS §10.2 "tap a line to edit it", §10.3):
 * a milestone's words and month, a recurring action's minutes and days, a metric target's
 * amount, or a first-week action's length. Also adds a line written by hand (P3-07) and takes
 * one out (Remove, with Undo on the screen: no confirmation dialog).
 *
 * An action's time in the week (P3-13) is here too: Spark's, until the person sets or clears it;
 * **Let Spark choose** gives it back. A linked task that has its own time keeps it.
 *
 * Saved on the device through the repository layer. A proposed line stays a proposal
 * (suggested) until the plan starts, and Change or Trim it reads it as left.
 */

import { useState } from "react";

import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { DayPicker } from "../../components/DayPicker";
import { TextField } from "../../components/Input";
import { Sheet } from "../../components/Sheet";
import { Stepper } from "../../components/Stepper";
import { TimeField } from "../../components/TimeField";
import { type DayKey, addDays, dayKey } from "../../lib/dates";
import type { Row } from "../../lib/goals";
import { addPlanLine, minutesEach } from "../../lib/goals";
import { update } from "../../lib/repo";
import { isoDays, metaOf } from "./guide";
import { type LineKind, type Month, type ShownSlot, type SlotDraft, dayWords, editedSlot, newLine } from "./plan";

const TITLE_LIMIT = 120;

interface PlanLineSheetProps {
  /** The line to edit; leave out (with `kind` and `goalId`) to add one. */
  line?: Row;
  kind?: LineKind;
  goalId?: string;
  metric?: Row;
  /** The goal's months, for a milestone's month (P3-07). */
  months?: Month[];
  /** The time the line has now, set or placed (P3-13). */
  slot?: ShownSlot;
  /** Whether this plan gives times. */
  canTime?: boolean;
  /** The existing task a one-off reuses. */
  task?: Row;
  onRemove?: () => void;
  onClose: () => void;
}

export function PlanLineSheet({ line, kind: newKind, goalId, metric, months = [], slot, canTime = false, task, onRemove, onClose }: PlanLineSheetProps) {
  const meta = line ? metaOf(line) : {};
  const kind = line ? (line.type === "milestone" ? "milestone" : String(meta.kind)) : newKind!;
  const rule = typeof meta.rrule === "string" ? meta.rrule : "";
  const minutes = Number(meta.est_minutes ?? 0);
  const goal = (meta.target ?? {}) as Record<string, unknown>;
  const inMinutes = metric?.type === "duration";

  const [title, setTitle] = useState(String(line?.title ?? ""));
  const [days, setDays] = useState<number[]>(line ? isoDays(slot?.rrule ?? rule) : [1, 3, 5]);
  const [each, setEach] = useState<number>((rule && minutesEach(minutes, rule)) || 30);
  const [length, setLength] = useState<number>(minutes || 30);
  const [value, setValue] = useState<number>(Number(goal.value ?? 0) / (inMinutes ? 60 : 1));
  const [monthKey, setMonthKey] = useState<string | undefined>(
    () => months.find((m) => String(meta.period_start ?? "").startsWith(m.key))?.key ?? months[0]?.key,
  );
  const month = months.find((m) => m.key === monthKey);

  // The time in the week: only on a line that's there, and not on a task with its own time.
  const today = dayKey();
  const timing = Boolean(line) && canTime && (kind === "action" || kind === "once") && !task?.start_time;
  const ownDay = task?.due_date as DayKey | null | undefined;
  const [shown] = useState<SlotDraft>(() => ({
    time: slot?.start_time ?? "",
    days: isoDays(slot?.rrule ?? rule),
    day: slot?.due_date ?? (meta.due_date as DayKey | null | undefined) ?? null,
    auto: false,
  }));
  const [time, setTime] = useState(shown.time);
  const [day, setDay] = useState<DayKey | null>(shown.day);
  const [auto, setAuto] = useState(false);
  const chosen = meta.start_time != null || meta.no_time === true || meta.due_date != null || time !== shown.time || day !== shown.day;

  const clean = title.trim().slice(0, TITLE_LIMIT);
  const ready =
    clean.length > 0 &&
    (kind !== "action" || days.length > 0) &&
    (kind !== "metric" || value > 0) &&
    (kind !== "milestone" || line || month);

  const save = async () => {
    if (!line) {
      const { type, row } = newLine(kind as LineKind, { title: clean, month, each, days, minutes: length });
      await addPlanLine(goalId!, type, row);
      onClose();
      return;
    }
    let metadata = meta;
    if (kind === "action" || kind === "once") {
      const next = { time, days, day: day ?? (time ? today : null), auto };
      metadata = editedSlot(meta, shown, next, kind === "action" ? each : length);
    }
    if (kind === "metric") metadata = { ...meta, target: { ...goal, value: value * (inMinutes ? 60 : 1) } };
    if (kind === "milestone" && month) metadata = { ...meta, period_start: month.start, period_end: month.end };
    await update("nodes", line.id, { title: clean, metadata });
    onClose();
  };

  return (
    <Sheet
      open
      onClose={onClose}
      title={kind === "milestone" ? "Milestone" : kind === "once" ? "This week" : "Every week"}
      footer={
        <>
          {line && onRemove && (
            <Button variant="ghost" onClick={onRemove}>
              Remove
            </Button>
          )}
          <span className="flex-1" />
          <Button variant="primary" disabled={!ready} onClick={() => void save()}>
            {line ? "Save" : "Add"}
          </Button>
        </>
      }
    >
      <div className="flex flex-col gap-5">
        <TextField
          label={kind === "milestone" ? "By then" : "What"}
          value={title}
          maxLength={TITLE_LIMIT}
          onChange={(e) => setTitle(e.target.value)}
        />
        {kind === "milestone" && months.length > 0 && (
          <div className="flex flex-col gap-2">
            <span className="type-meta">Month</span>
            <ChipGroup label="Month">
              {months.map((m) => (
                <Chip key={m.key} selected={m.key === monthKey} onClick={() => setMonthKey(m.key)}>
                  {m.label}
                </Chip>
              ))}
            </ChipGroup>
          </div>
        )}
        {kind === "action" && (
          <>
            <Stepper label="Each time" value={each} onChange={setEach} step={5} min={5} max={240} unit="min" />
            <DayPicker label="Days" value={days} onChange={setDays} />
          </>
        )}
        {kind === "once" && (
          <Stepper label="How long" value={length} onChange={setLength} step={5} min={5} max={600} unit="min" />
        )}
        {timing && (
          <div className="flex flex-col gap-4">
            {kind === "once" && !ownDay && (
              <div className="flex flex-col gap-2">
                <span className="type-meta">Day</span>
                <ChipGroup label="Day">
                  {Array.from({ length: 7 }, (_, n) => addDays(today, n)).map((d) => (
                    <Chip
                      key={d}
                      selected={!auto && d === day}
                      onClick={() => {
                        setDay(d);
                        setAuto(false);
                      }}
                    >
                      {dayWords(d, today)}
                    </Chip>
                  ))}
                </ChipGroup>
              </div>
            )}
            <TimeField
              id="plan-line-time"
              label="Time (optional)"
              value={auto ? "" : time}
              onChange={(value) => {
                setTime(value);
                setAuto(false);
              }}
            />
            {auto ? (
              <p className="type-caption">Spark finds it a time when you save.</p>
            ) : (
              chosen && (
                <Button variant="ghost" className="-ml-3 self-start" onClick={() => setAuto(true)}>
                  Let Spark choose
                </Button>
              )
            )}
          </div>
        )}
        {kind === "metric" && (
          <Stepper
            label={goal.per === "day" ? "Each day" : "Each week"}
            value={value}
            onChange={setValue}
            step={inMinutes ? 5 : 1}
            min={0}
            unit={inMinutes ? "min" : String(metric?.unit ?? "")}
          />
        )}
      </div>
    </Sheet>
  );
}
