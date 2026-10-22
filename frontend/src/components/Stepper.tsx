import { formatValue } from "../lib/format";
import { IconButton } from "./Button";

interface StepperProps {
  label: string;
  value: number | null;
  onChange: (value: number) => void;
  step?: number;
  min?: number;
  max?: number;
  unit?: string;
  /** Where the first tap starts from while nothing is logged: "+" gives it, "−" a step under it. */
  start?: number;
}

/**
 * Number stepper (design-system.md §7): round 44 px − / + buttons with a 1 px line-strong
 * border around a Fraunces readout; the unit in Commissioner 13, muted.
 */
export function Stepper({ label, value, onChange, step = 1, min = 0, max = Infinity, unit, start }: StepperProps) {
  const first = start ?? min;
  const current = value ?? first;
  const set = (next: number) => onChange(Math.min(max, Math.max(min, Math.round(next / step) * step)));
  return (
    <div role="group" aria-label={label} className="flex items-center gap-4">
      <IconButton
        icon="minus"
        label={`Less ${label.toLowerCase()}`}
        variant="secondary"
        disabled={value !== null && current <= min}
        onClick={() => set(current - step)}
      />
      <output aria-live="polite" className="min-w-16 text-center">
        <span className="type-value">{value === null ? "–" : formatValue(value)}</span>
        {unit && <span className="ml-1 font-ui text-[0.8125rem] text-ink-muted">{unit}</span>}
      </output>
      <IconButton
        icon="plus"
        label={`More ${label.toLowerCase()}`}
        variant="secondary"
        disabled={current >= max}
        onClick={() => set(value === null ? first : current + step)}
      />
    </div>
  );
}
