/**
 * The Brain graph's toolbar pieces (SCREENS §4.7, as in the canvas mockups): the scope as a
 * segmented "Around this · Everything", and the Type, Area and Time filters as chips with
 * ▾ (a small sheet on phones, a popover on desktop). The page lays them out: on a phone
 * the scope shares a row with the status pill and the chips sit under it; on desktop
 * they share one row with the title, the search field and the pill.
 */

import { type ReactNode, useEffect, useRef, useState } from "react";

import { Chip, ChipGroup } from "../../components/Chip";
import { Sheet } from "../../components/Sheet";
import type { SyncRow } from "../../lib/db";
import { Popover } from "./BrainSearch";
import { FILTER_TYPES, type Filters, TIME_CHOICES, chipLabels } from "./state";

type Menu = "types" | "areas" | "time";

export function ScopeSwitch({ everything, onScope }: { everything: boolean; onScope: (everything: boolean) => void }) {
  const segment = (on: boolean) =>
    `type-body-s inline-flex min-h-[40px] items-center rounded-full px-4 transition-colors duration-[var(--dur-quick)] ease-calm ${
      on ? "bg-ink text-on-ink" : "text-ink"
    }`;
  return (
    <div role="group" aria-label="Scope" className="inline-flex shrink-0 rounded-full border border-line-strong p-[3px]">
      <button type="button" aria-pressed={!everything} className={segment(!everything)} onClick={() => onScope(false)}>
        Around this
      </button>
      <button type="button" aria-pressed={everything} className={segment(everything)} onClick={() => onScope(true)}>
        Everything
      </button>
    </div>
  );
}

const toggle = <T,>(list: readonly T[], item: T): T[] =>
  list.includes(item) ? list.filter((x) => x !== item) : [...list, item];

interface FilterChipsProps {
  filters: Filters;
  onFilters: (filters: Filters) => void;
  areas: SyncRow[];
  desktop: boolean;
}

export function FilterChips({ filters, onFilters, areas, desktop }: FilterChipsProps) {
  const [menu, setMenu] = useState<Menu | null>(null);
  const live = areas.filter((a) => !a.deleted_at);
  const labels = chipLabels(filters, new Map(live.map((a) => [a.id, String(a.name)])));

  const body = (which: Menu): ReactNode => {
    if (which === "types") {
      return (
        <ChipGroup label="Types">
          {FILTER_TYPES.map((t) => (
            <Chip
              key={t.key}
              selected={filters.types.includes(t.key)}
              onClick={() => onFilters({ ...filters, types: toggle(filters.types, t.key) })}
            >
              {t.label}
            </Chip>
          ))}
          <Chip selected={filters.types.length === 0} onClick={() => onFilters({ ...filters, types: [] })}>
            All types
          </Chip>
        </ChipGroup>
      );
    }
    if (which === "areas") {
      return (
        <ChipGroup label="Areas">
          {live.map((a) => (
            <Chip
              key={a.id}
              selected={filters.areas.includes(a.id)}
              onClick={() => onFilters({ ...filters, areas: toggle(filters.areas, a.id) })}
            >
              {String(a.name)}
            </Chip>
          ))}
          <Chip selected={filters.areas.length === 0} onClick={() => onFilters({ ...filters, areas: [] })}>
            All areas
          </Chip>
        </ChipGroup>
      );
    }
    return (
      <ChipGroup label="Time">
        {TIME_CHOICES.map((c) => (
          <Chip
            key={c.label}
            selected={filters.days === c.days}
            onClick={() => {
              onFilters({ ...filters, days: c.days });
              setMenu(null);
            }}
          >
            {c.label}
          </Chip>
        ))}
      </ChipGroup>
    );
  };

  const TITLES: Record<Menu, string> = { types: "Show types", areas: "Show areas", time: "Show from" };

  return (
    <div role="group" aria-label="Filters" className="flex items-center gap-2">
      {(["types", "areas", "time"] as const).map((which) => (
        <FilterChip
          key={which}
          label={labels[which]}
          open={menu === which}
          desktop={desktop}
          title={TITLES[which]}
          onOpen={() => setMenu(menu === which ? null : which)}
          onClose={() => setMenu(null)}
        >
          {body(which)}
        </FilterChip>
      ))}
    </div>
  );
}

function FilterChip({
  label,
  title,
  open,
  desktop,
  onOpen,
  onClose,
  children,
}: {
  label: string;
  title: string;
  open: boolean;
  desktop: boolean;
  onOpen: () => void;
  onClose: () => void;
  children: ReactNode;
}) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open || !desktop) return;
    const outside = (e: PointerEvent) => !box.current?.contains(e.target as Node) && onClose();
    const esc = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", esc);
    };
  }, [open, desktop, onClose]);
  return (
    <div ref={box} className="relative shrink-0">
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="dialog"
        onClick={onOpen}
        className="type-body-s inline-flex min-h-tap items-center gap-1.5 whitespace-nowrap rounded-full border border-line-strong px-4 text-ink"
      >
        {label}
        <span aria-hidden="true" className="text-[0.625rem]">
          ▼
        </span>
      </button>
      {desktop ? (
        open && (
          <Popover className="left-0 top-[calc(100%+8px)] w-[320px]">
            <p className="type-title mb-3">{title}</p>
            {children}
          </Popover>
        )
      ) : (
        <Sheet open={open} onClose={onClose} title={title}>
          {children}
        </Sheet>
      )}
    </div>
  );
}
