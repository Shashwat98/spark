/**
 * Editing one line of a proposed plan (SCREENS §10.2 "tap a line to edit it", §10.3): a
 * milestone's words, a recurring action's minutes and days, a metric target's amount, or a
 * first-week action's length. Saved on the device through the repository layer; the line
 * stays a proposal (suggested) until the plan starts, and Change or Trim it reads it as left.
 */

import { useState } from "react";

import { Button } from "../../components/Button";
import { DayPicker } from "../../components/DayPicker";
import { TextField } from "../../components/Input";
import { Sheet } from "../../components/Sheet";
import { Stepper } from "../../components/Stepper";
import type { Row } from "../../lib/goals";
import { minutesEach } from "../../lib/goals";
import { update } from "../../lib/repo";
import { editedAction, isoDays, metaOf } from "./guide";

const TITLE_LIMIT = 120;

interface PlanLineSheetProps {
  line: Row;
  metric?: Row;
  onClose: () => void;
}

export function PlanLineSheet({ line, metric, onClose }: PlanLineSheetProps) {
  const meta = metaOf(line);
  const kind = line.type === "milestone" ? "milestone" : String(meta.kind);
  const rule = typeof meta.rrule === "string" ? meta.rrule : "";
  const minutes = Number(meta.est_minutes ?? 0);
  const goal = (meta.target ?? {}) as Record<string, unknown>;
  const inMinutes = metric?.type === "duration";

  const [title, setTitle] = useState(String(line.title ?? ""));
  const [days, setDays] = useState<number[]>(isoDays(rule));
  const [each, setEach] = useState<number>((rule && minutesEach(minutes, rule)) || 30);
  const [length, setLength] = useState<number>(minutes || 30);
  const [value, setValue] = useState<number>(Number(goal.value ?? 0) / (inMinutes ? 60 : 1));

  const clean = title.trim().slice(0, TITLE_LIMIT);
  const ready = clean.length > 0 && (kind !== "action" || days.length > 0) && (kind !== "metric" || value > 0);

  const save = async () => {
    let metadata = meta;
    if (kind === "action") metadata = editedAction(meta, each, days);
    if (kind === "once") metadata = { ...meta, est_minutes: length };
    if (kind === "metric") metadata = { ...meta, target: { ...goal, value: value * (inMinutes ? 60 : 1) } };
    await update("nodes", line.id, { title: clean, metadata });
    onClose();
  };

  return (
    <Sheet
      open
      onClose={onClose}
      title={kind === "milestone" ? "Milestone" : kind === "once" ? "This week" : "Every week"}
      footer={
        <Button disabled={!ready} onClick={() => void save()}>
          Save
        </Button>
      }
    >
      <div className="flex flex-col gap-5">
        <TextField
          label={kind === "milestone" ? "By then" : "What"}
          value={title}
          maxLength={TITLE_LIMIT}
          onChange={(e) => setTitle(e.target.value)}
        />
        {kind === "action" && (
          <>
            <Stepper label="Each time" value={each} onChange={setEach} step={5} min={5} max={240} unit="min" />
            <DayPicker label="Days" value={days} onChange={setDays} />
          </>
        )}
        {kind === "once" && (
          <Stepper label="How long" value={length} onChange={setLength} step={5} min={5} max={600} unit="min" />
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
