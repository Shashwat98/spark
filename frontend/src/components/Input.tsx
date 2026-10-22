/**
 * Inputs (design-system.md §7). Always 16 px so Android doesn't zoom on focus
 * (DESIGN.md §3). Real <input>/<textarea> with a real label.
 */

import { forwardRef, type InputHTMLAttributes, type TextareaHTMLAttributes } from "react";

const FIELD =
  "w-full border border-line-strong bg-surface font-ui text-base text-ink " +
  "placeholder:text-ink-muted disabled:text-ink-dim";

interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  /** Hide the label visually but keep it for screen readers. */
  hideLabel?: boolean;
}

/** Single-line field: a pill, height 50. The quick-log field is this with "What happened?". */
export const TextField = forwardRef<HTMLInputElement, TextFieldProps>(function TextField(
  { label, hideLabel = false, className = "", id, ...rest },
  ref,
) {
  const fieldId = id ?? `field-${label.replace(/\W+/g, "-").toLowerCase()}`;
  return (
    <div className={className}>
      <label htmlFor={fieldId} className={hideLabel ? "sr-only" : "type-meta mb-1.5 block"}>
        {label}
      </label>
      <input ref={ref} id={fieldId} className={`${FIELD} h-[50px] rounded-full px-5`} {...rest} />
    </div>
  );
});

interface TextAreaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  hideLabel?: boolean;
}

/** Multi-line field: the same, with 22 px corners. */
export function TextArea({ label, hideLabel = false, className = "", id, ...rest }: TextAreaProps) {
  const fieldId = id ?? `area-${label.replace(/\W+/g, "-").toLowerCase()}`;
  return (
    <div className={className}>
      <label htmlFor={fieldId} className={hideLabel ? "sr-only" : "type-meta mb-1.5 block"}>
        {label}
      </label>
      <textarea id={fieldId} className={`${FIELD} min-h-28 rounded-l px-4 py-3`} {...rest} />
    </div>
  );
}
