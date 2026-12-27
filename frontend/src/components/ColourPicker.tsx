/**
 * Choosing a goal's or a read calendar's colour (P3-14, D-114): "No colour" and the four in
 * design-system §1, as 44 px round choices with their names said, the chosen one ringed and
 * ticked. Not in design-system §7's anatomy: composed, flagged in DESIGN_REVIEW.
 */

import { COLOURS, type Colour, colourVar } from "../lib/colours";
import { Icon } from "./icons";

interface ColourPickerProps {
  /** For screen readers: "Colour of Run 5 km". */
  label: string;
  value: Colour | null;
  onChange: (colour: Colour | null) => void;
  disabled?: boolean;
}

export function ColourPicker({ label, value, onChange, disabled = false }: ColourPickerProps) {
  const choices: { id: Colour | null; name: string }[] = [{ id: null, name: "No colour" }, ...COLOURS];
  return (
    <div role="group" aria-label={label} className="-ml-1.5 flex flex-wrap gap-1">
      {choices.map((c) => {
        const on = c.id === value;
        return (
          <button
            key={c.name}
            type="button"
            aria-label={c.name}
            title={c.name}
            aria-pressed={on}
            disabled={disabled}
            onClick={() => onChange(c.id)}
            className="flex size-tap items-center justify-center rounded-full disabled:opacity-50"
          >
            <span
              aria-hidden="true"
              className={`flex size-8 items-center justify-center rounded-full border ${on ? "border-ink" : "border-transparent"}`}
            >
              <span
                className="flex size-6 items-center justify-center rounded-full border-[1.5px] text-paper"
                style={{ borderColor: colourVar(c.id), background: c.id ? colourVar(c.id) : "transparent" }}
              >
                {on && <Icon name="check" size={14} strokeWidth={2.2} className={c.id ? undefined : "text-ink"} />}
              </span>
            </span>
          </button>
        );
      })}
    </div>
  );
}
