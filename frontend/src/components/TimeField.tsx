/**
 * An optional time of day (P3-12, D-098h): the browser's own time picker, with a way back to
 * no time (not every browser's picker has one). Composed from TextField; flagged for review.
 */

import { Button } from "./Button";
import { TextField } from "./Input";

interface TimeFieldProps {
  id: string;
  label: string;
  /** "HH:MM", or "" for no time. */
  value: string;
  onChange: (value: string) => void;
}

export function TimeField({ id, label, value, onChange }: TimeFieldProps) {
  return (
    <div className="flex items-end gap-2">
      <TextField
        id={id}
        label={label}
        type="time"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="min-w-0 flex-1"
      />
      {value && (
        <Button variant="ghost" onClick={() => onChange("")}>
          No time
        </Button>
      )}
    </div>
  );
}
