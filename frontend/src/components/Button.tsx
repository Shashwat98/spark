/**
 * Buttons (design-system.md §7). One primary per screen at most. All controls are at
 * least 44 × 44, with the accent focus ring from tokens.css.
 */

import type { ButtonHTMLAttributes, ReactNode } from "react";

import { Icon, type IconName } from "./icons";

type Variant = "primary" | "secondary" | "ghost";

const BASE =
  "inline-flex min-h-tap min-w-tap items-center justify-center gap-2 rounded-full " +
  "transition-colors duration-[var(--dur-quick)] ease-calm disabled:cursor-not-allowed";

const VARIANTS: Record<Variant, string> = {
  // Ink-filled pill, height 48, padding 0 20.
  primary: "h-12 bg-ink px-5 type-body text-on-ink disabled:bg-ink-dim",
  // Transparent with a line-strong hairline.
  secondary: "border border-line-strong px-5 type-body text-ink disabled:text-ink-dim",
  // Text only; underline on hover where hover exists (desktop).
  ghost: "px-3 type-body text-ink [@media(hover:hover)]:hover:underline underline-offset-4",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  children: ReactNode;
}

export function Button({ variant = "secondary", className = "", type = "button", ...rest }: ButtonProps) {
  return <button type={type} className={`${BASE} ${VARIANTS[variant]} ${className}`} {...rest} />;
}

interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  icon: IconName;
  /** Required: icon-only buttons need an accessible name (DESIGN.md §9.7). */
  label: string;
  variant?: "primary" | "secondary" | "plain";
  size?: 44 | 50;
}

/** Round icon button. The primary one is the ink-filled 50 px circle (Today's capture "+"). */
export function IconButton({
  icon,
  label,
  variant = "plain",
  size = 44,
  className = "",
  type = "button",
  ...rest
}: IconButtonProps) {
  const look =
    variant === "primary"
      ? "bg-ink text-on-ink"
      : variant === "secondary"
        ? "border border-line-strong text-ink disabled:text-ink-dim"
        : "text-ink";
  return (
    <button
      type={type}
      aria-label={label}
      title={label}
      className={`${BASE} shrink-0 ${look} ${className}`}
      style={{ width: size, height: size }}
      {...rest}
    >
      <Icon name={icon} size={variant === "primary" ? 24 : 22} />
    </button>
  );
}

interface AIActionProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "disabled"> {
  children: ReactNode;
  /** Why it can't run now, e.g. "Needs the laptop". When set, the action is disabled. */
  unavailable?: string | null;
}

/**
 * An action that needs the laptop's AI. When it can't run it stays visible and in place:
 * disabled, dashed line-strong outline, ink-dim text and a short reason beside it. Never
 * hidden and never shown as an error (DESIGN.md §4, design-system §7).
 */
export function AIAction({ children, unavailable, className = "", type = "button", ...rest }: AIActionProps) {
  if (!unavailable) {
    return (
      <Button variant="secondary" type={type} className={className} {...rest}>
        {children}
      </Button>
    );
  }
  return (
    <span className={`inline-flex flex-wrap items-center gap-x-3 gap-y-1 ${className}`}>
      <button
        type={type}
        disabled
        aria-describedby={undefined}
        className={`${BASE} border border-dashed border-line-strong px-5 type-body text-ink-dim`}
        {...rest}
      >
        {children}
      </button>
      <span className="type-caption">{unavailable}</span>
    </span>
  );
}
