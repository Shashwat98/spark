/**
 * Weekday toggles: M T W T F S S as 44 px round chips, full day names for screen readers
 * (SCREENS.md §3.7). ISO weekdays, 1 = Monday. `single` keeps exactly one day (weekly).
 */

import { WEEKDAYS } from "../features/track/rules";

interface DayPickerProps {
  label: string;
  value: number[];
  onChange: (days: number[]) => void;
  single?: boolean;
}

export function DayPicker({ label, value, onChange, single = false }: DayPickerProps) {
  const toggle = (iso: number) => {
    if (single) onChange([iso]);
    else onChange(value.includes(iso) ? value.filter((d) => d !== iso) : [...value, iso].sort());
  };
  return (
    <div role="group" aria-label={label} className="flex justify-between gap-1 sm:justify-start sm:gap-2">
      {WEEKDAYS.map((day) => {
        const on = value.includes(day.iso);
        return (
          <button
            key={day.iso}
            type="button"
            aria-label={day.name}
            aria-pressed={on}
            onClick={() => toggle(day.iso)}
            className={
              "flex size-tap items-center justify-center rounded-full border type-body-s " +
              "transition-colors duration-[var(--dur-quick)] ease-calm " +
              (on ? "border-ink bg-ink text-on-ink" : "border-line-strong text-ink")
            }
          >
            {day.short}
          </button>
        );
      })}
    </div>
  );
}
