/**
 * The 1–5 scale as moon phases (design-system.md §7, D-021): new (outline only) →
 * crescent → half → gibbous → full, the lit part filled with ink. Five 44 px buttons,
 * the selected one with a 1 px ink ring. Never relabelled with emoji or faces.
 */

const LIT: Record<number, string | null> = {
  1: null,
  2: "M12 2 A10 10 0 0 1 12 22 A6 10 0 0 0 12 2 Z",
  3: "M12 2 A10 10 0 0 1 12 22 Z",
  4: "M12 2 A10 10 0 0 1 12 22 A6 10 0 0 1 12 2 Z",
  5: "M12 2 A10 10 0 0 1 12 22 A10 10 0 0 1 12 2 Z",
};

export function Moon({ phase, size = 22 }: { phase: 1 | 2 | 3 | 4 | 5; size?: number }) {
  const lit = LIT[phase];
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth={1.5} />
      {lit && <path d={lit} fill="currentColor" />}
    </svg>
  );
}

interface MoonScaleProps {
  /** What's being rated, e.g. "Sleep quality". */
  label: string;
  value: number | null;
  onChange: (value: 1 | 2 | 3 | 4 | 5) => void;
  /** Optional words for the ends (SCREENS.md §7.3), e.g. { 1: "drained", 5: "great" }. */
  labels?: Partial<Record<"1" | "5", string>>;
}

const PHASES = [1, 2, 3, 4, 5] as const;

export function MoonScale({ label, value, onChange, labels }: MoonScaleProps) {
  const groupLabel = value ? `${label}, ${value} of 5` : `${label}, not logged`;
  const short = label.split(" ").at(-1) ?? label;
  return (
    <div>
      <div role="group" aria-label={groupLabel} className="flex justify-between gap-1">
        {PHASES.map((phase) => (
          <button
            key={phase}
            type="button"
            aria-label={`${short[0]?.toUpperCase()}${short.slice(1)} ${phase}`}
            aria-pressed={value === phase}
            onClick={() => onChange(phase)}
            className={
              "flex size-tap items-center justify-center rounded-full text-ink " +
              "transition-shadow duration-[var(--dur-quick)] ease-calm " +
              "aria-pressed:shadow-[inset_0_0_0_1px_var(--ink)]"
            }
          >
            <Moon phase={phase} />
          </button>
        ))}
      </div>
      {(labels?.["1"] || labels?.["5"]) && (
        <div className="type-caption mt-1 flex justify-between px-1" aria-hidden="true">
          <span>{labels?.["1"]}</span>
          <span>{labels?.["5"]}</span>
        </div>
      )}
    </div>
  );
}
