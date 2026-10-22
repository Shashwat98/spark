/**
 * A tracker on Today (SCREENS.md §2.4): one panel, its consistency caption top right, and
 * one tap-first control per metric. Every change saves itself (useLog); tapping a chosen
 * chip or moon again clears it. A logged panel simply shows its values.
 */

import { Link } from "@tanstack/react-router";
import { type ReactNode, useId, useState } from "react";

import { Chip, ChipGroup } from "../../components/Chip";
import { TextField } from "../../components/Input";
import { MoonScale } from "../../components/MoonScale";
import { Panel } from "../../components/Panel";
import { Stepper } from "../../components/Stepper";
import type { DayKey } from "../../lib/dates";
import type { Event, Metric } from "../../lib/types";
import type { TodayTracker } from "./data";
import { DEFAULT_QUICK_MINUTES, stepFor } from "./helpers";
import { useLog } from "./useLog";

interface ControlProps {
  metric: Metric;
  day: DayKey;
  log: Event | null;
  last: number | undefined;
  labelId: string;
}

function NumberControl({ metric, day, log, last }: ControlProps) {
  const { value, change } = useLog(metric.id, day, log);
  const target = (metric.target as { value?: number } | null)?.value;
  const step = stepFor(metric);
  return (
    <Stepper
      label={metric.name}
      value={value?.value_num ?? null}
      onChange={(n) => change({ value_num: n })}
      step={step}
      unit={metric.unit ?? undefined}
      start={last ?? target ?? step}
    />
  );
}

function DurationControl({ metric, day, log, labelId }: ControlProps) {
  const { value, change, commit } = useLog(metric.id, day, log);
  const quick = (metric.options?.quick_minutes as number[] | undefined) ?? DEFAULT_QUICK_MINUTES;
  const seconds = value?.value_num ?? null;
  const minutes = seconds === null ? null : Math.round(seconds / 60);
  const isQuick = minutes !== null && quick.includes(minutes);
  const [other, setOther] = useState(false);
  const showOther = other || (minutes !== null && !isQuick);
  const fieldId = useId();
  return (
    <div>
      <ChipGroup label={metric.name} equal>
        {quick.map((m, i) => (
          <Chip
            key={m}
            selected={!showOther && minutes === m}
            aria-label={`${m} minutes`}
            onClick={() => {
              setOther(false);
              change(minutes === m && !showOther ? null : { value_num: m * 60 });
            }}
          >
            {i === 0 ? `${m} min` : m}
          </Chip>
        ))}
        <Chip
          selected={showOther}
          aria-label="Other amount"
          onClick={() => {
            if (showOther && minutes !== null && !isQuick) change(null);
            setOther(!showOther);
          }}
        >
          {showOther && minutes !== null && !isQuick ? `${minutes} min` : "Other"}
        </Chip>
      </ChipGroup>
      {showOther && (
        <TextField
          id={fieldId}
          label={`${metric.name}, minutes`}
          hideLabel
          className="mt-2"
          type="number"
          inputMode="numeric"
          min={0}
          placeholder="Minutes"
          aria-describedby={labelId}
          defaultValue={minutes !== null && !isQuick ? String(minutes) : ""}
          onChange={(e) => {
            const n = Number(e.target.value);
            change(e.target.value === "" || !(n >= 0) ? null : { value_num: Math.round(n) * 60 }, { announce: false });
          }}
          onBlur={commit}
        />
      )}
    </div>
  );
}

function ScaleControl({ metric, day, log }: ControlProps) {
  const { value, change } = useLog(metric.id, day, log);
  const current = value?.value_num ?? null;
  return (
    <MoonScale
      label={metric.name}
      value={current}
      labels={metric.options?.labels as Partial<Record<"1" | "5", string>> | undefined}
      onChange={(n) => change(n === current ? null : { value_num: n })}
    />
  );
}

function ChoiceControl({ metric, day, log }: ControlProps) {
  const { value, change } = useLog(metric.id, day, log);
  const choices = (metric.options?.choices as string[] | undefined) ?? [];
  const current = value?.value_text ?? null;
  return (
    <ChipGroup label={metric.name} equal>
      {choices.map((choice) => (
        <Chip
          key={choice}
          selected={current === choice}
          onClick={() => change(current === choice ? null : { value_text: choice })}
        >
          {choice}
        </Chip>
      ))}
    </ChipGroup>
  );
}

function BooleanControl({ metric, day, log }: ControlProps) {
  const { value, change } = useLog(metric.id, day, log);
  const current = value?.value_num ?? null;
  const pick = (n: 0 | 1) => change(current === n ? null : { value_num: n });
  return (
    <ChipGroup label={metric.name} equal>
      <Chip selected={current === 1} onClick={() => pick(1)}>
        Yes
      </Chip>
      <Chip selected={current === 0} onClick={() => pick(0)}>
        Not today
      </Chip>
    </ChipGroup>
  );
}

function TextControl({ metric, day, log }: ControlProps) {
  const { value, change, commit } = useLog(metric.id, day, log);
  const fieldId = useId();
  return (
    <TextField
      id={fieldId}
      label={metric.name}
      hideLabel
      maxLength={5000}
      enterKeyHint="done"
      value={value?.value_text ?? ""}
      onChange={(e) => change(e.target.value.trim() ? { value_text: e.target.value } : null, { announce: false })}
      onBlur={commit}
      onKeyDown={(e) => {
        if (e.key === "Enter") e.currentTarget.blur();
      }}
    />
  );
}

const CONTROLS: Record<string, (props: ControlProps) => ReactNode> = {
  number: NumberControl,
  duration: DurationControl,
  scale: ScaleControl,
  choice: ChoiceControl,
  boolean: BooleanControl,
  text: TextControl,
};

export function TrackerPanel({ tracker, day }: { tracker: TodayTracker; day: DayKey }) {
  const titleId = useId();
  const single = tracker.metrics.length === 1 && tracker.metrics[0]!.name.toLowerCase() === tracker.name.toLowerCase();
  return (
    <Panel role="group" aria-labelledby={titleId}>
      <div className="flex items-baseline justify-between gap-3">
        {/* The name and the caption open metric history (SCREENS §8.1). */}
        <h3 id={titleId} className="type-title">
          <Link
            to="/history/$metricId"
            params={{ metricId: tracker.metrics[0]!.id }}
            className="inline-flex min-h-tap items-center underline-offset-4 [@media(hover:hover)]:hover:underline"
          >
            {tracker.name}
          </Link>
        </h3>
        {tracker.caption && (
          <Link
            to="/history/$metricId"
            params={{ metricId: tracker.metrics[0]!.id }}
            aria-label={`${tracker.name} history: ${tracker.caption}`}
            className="type-caption inline-flex min-h-tap items-center text-right"
          >
            {tracker.caption}
          </Link>
        )}
      </div>
      <div className="mt-2 space-y-3">
        {tracker.metrics.map((metric) => {
          const Control = CONTROLS[metric.type];
          const labelId = `${titleId}-${metric.id}`;
          if (!Control) return null;
          return (
            <div key={metric.id}>
              {!single && (
                <p id={labelId} className="type-meta mb-1.5">
                  {metric.name}
                </p>
              )}
              <Control
                metric={metric}
                day={day}
                log={tracker.logs[metric.id] ?? null}
                last={tracker.lastValues[metric.id]}
                labelId={labelId}
              />
            </div>
          );
        })}
      </div>
    </Panel>
  );
}
