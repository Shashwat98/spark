/**
 * An on/off switch (SCREENS.md §7.2 and §14: role="switch"). Not in design-system §7's
 * anatomy, so it's composed from the tokens and flagged for review (D-051): a 44 × 26
 * pill with a line-strong edge; on = ink fill with an on-ink knob. The whole row is the
 * tap target (≥ 44 px).
 */

import { useId } from "react";

interface SwitchProps {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  /** Muted line under the label. */
  description?: string;
  disabled?: boolean;
}

export function Switch({ label, checked, onChange, description, disabled = false }: SwitchProps) {
  const labelId = useId();
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-labelledby={labelId}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className="flex min-h-[52px] w-full items-center gap-4 py-2 text-left disabled:text-ink-dim"
    >
      <span className="min-w-0 flex-1">
        <span id={labelId} className="type-body block">
          {label}
        </span>
        {description && <span className="type-caption block">{description}</span>}
      </span>
      <span
        aria-hidden="true"
        className={
          "relative inline-flex h-[26px] w-11 shrink-0 items-center rounded-full border transition-colors " +
          "duration-[var(--dur-quick)] ease-calm " +
          (checked ? "border-ink bg-ink" : "border-line-strong")
        }
      >
        <span
          className={
            "absolute size-[18px] rounded-full transition-transform duration-[var(--dur-quick)] ease-calm " +
            (checked ? "translate-x-[21px] bg-on-ink" : "translate-x-[3px] bg-ink-muted")
          }
        />
      </span>
    </button>
  );
}
