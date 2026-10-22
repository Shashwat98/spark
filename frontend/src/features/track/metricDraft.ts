/** The metric editor's form state and its conversion to stored config (D-027, D-040). */

import type { Metric, MetricType } from "../../lib/types";
import type { MetricConfig } from "./rules";

export interface MetricDraft {
  type: MetricType;
  unit: string;
  step: string;
  quickMinutes: string;
  label1: string;
  label5: string;
  choices: string[];
  targetValue: string;
  targetPer: "day" | "week";
}

export function draftFrom(metric: Metric | null): MetricDraft {
  const options = (metric?.options ?? {}) as Record<string, unknown>;
  const labels = (options.labels ?? {}) as Record<string, string>;
  const target = metric?.target as { value: number; per: "day" | "week" } | null | undefined;
  const isDuration = metric?.type === "duration";
  return {
    type: (metric?.type as MetricType | undefined) ?? "number",
    unit: metric?.unit ?? "",
    step: options.step !== undefined ? String(options.step) : "",
    quickMinutes: Array.isArray(options.quick_minutes) ? (options.quick_minutes as number[]).join(", ") : "",
    label1: labels["1"] ?? "",
    label5: labels["5"] ?? "",
    choices: Array.isArray(options.choices) ? (options.choices as string[]) : ["", ""],
    targetValue: target ? String(isDuration ? target.value / 60 : target.value) : "",
    targetPer: target?.per ?? "day",
  };
}

/** The draft as stored config (durations: minutes in the form, seconds stored; D-040). */
export function configFrom(draft: MetricDraft): MetricConfig {
  const number = (text: string) => (text.trim() === "" ? undefined : Number(text.replace(",", ".")));
  const target = number(draft.targetValue);
  const withTarget = draft.type === "number" || draft.type === "duration";
  let options: Record<string, unknown> | null = null;
  if (draft.type === "number" && number(draft.step) !== undefined) options = { step: number(draft.step) };
  if (draft.type === "duration" && draft.quickMinutes.trim()) {
    options = { quick_minutes: draft.quickMinutes.split(/[,\s]+/).filter(Boolean).map(Number) };
  }
  if (draft.type === "scale" && (draft.label1.trim() || draft.label5.trim())) {
    options = {
      labels: {
        ...(draft.label1.trim() ? { "1": draft.label1.trim() } : {}),
        ...(draft.label5.trim() ? { "5": draft.label5.trim() } : {}),
      },
    };
  }
  if (draft.type === "choice") options = { choices: draft.choices.map((c) => c.trim()).filter(Boolean) };
  return {
    type: draft.type,
    unit: draft.type === "number" ? draft.unit.trim() || null : null,
    options,
    target:
      withTarget && target !== undefined
        ? { value: draft.type === "duration" ? target * 60 : target, per: draft.targetPer, direction: "at_least" }
        : null,
  };
}
