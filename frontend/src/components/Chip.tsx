/**
 * Chips (design-system.md §7): height 44, fully round, 1 px line-strong, type-body-s.
 * Selected = ink fill with on-ink text and aria-pressed. Quick-amount chips share their
 * row equally (`equal`), and wrap to a second line rather than shrinking text (DESIGN §8).
 */

import type { ButtonHTMLAttributes, ReactNode } from "react";

interface ChipProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  selected?: boolean;
  /** Dashed accent: a companion suggestion ("+ Solar wind"), not yours yet. */
  suggested?: boolean;
  children: ReactNode;
}

export function Chip({ selected = false, suggested = false, className = "", type = "button", ...rest }: ChipProps) {
  const look = suggested
    ? "border-dashed border-accent text-accent"
    : "border-line-strong text-ink aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-on-ink";
  return (
    <button
      type={type}
      aria-pressed={suggested ? undefined : selected}
      className={
        "inline-flex min-h-tap items-center justify-center rounded-full border px-4 type-body-s " +
        `transition-colors duration-[var(--dur-quick)] ease-calm disabled:text-ink-dim ${look} ${className}`
      }
      {...rest}
    />
  );
}

interface ChipGroupProps {
  label: string;
  children: ReactNode;
  /** Equal-width chips sharing the row (choice and quick-amount chips). */
  equal?: boolean;
  className?: string;
}

export function ChipGroup({ label, children, equal = false, className = "" }: ChipGroupProps) {
  return (
    <div
      role="group"
      aria-label={label}
      className={`flex flex-wrap gap-2 ${equal ? "[&>*]:flex-1 [&>*]:px-2" : ""} ${className}`}
    >
      {children}
    </div>
  );
}
