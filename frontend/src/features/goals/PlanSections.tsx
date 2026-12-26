/**
 * A plan's lines as SCREENS §10.3 lists them: monthly milestones (month in Fraunces 16, then
 * the milestone), every week (target and its hours), and this week's actions. While it's a
 * proposal (not started) each section is a dashed accent panel, and a tap on a line opens its
 * edit sheet. Shared by the guide's steps 2 and 3 and the plan screen; the plan screen also
 * adds lines by hand before it starts (`onAdd`, P3-07), so its sections show even when empty.
 */

import type { ReactNode } from "react";

import { Icon } from "../../components/icons";
import { dayKey } from "../../lib/dates";
import type { Row } from "../../lib/goals";
import { duration, metaOf, monthOf, weeklyCaption } from "./guide";
import { type LineKind, type ShownSlot, slotCaption } from "./plan";

interface SectionProps {
  label: string;
  proposal: boolean;
  children: ReactNode;
}

function Section({ label, proposal, children }: SectionProps) {
  return (
    <section aria-label={label} className="flex flex-col gap-2">
      <h2 className="type-meta">{label}</h2>
      <ul
        className={
          "flex flex-col rounded-l px-4 py-1 " +
          (proposal ? "border border-dashed border-accent" : "bg-surface")
        }
      >
        {children}
      </ul>
    </section>
  );
}

interface LineProps {
  lead?: ReactNode;
  title: string;
  caption?: string;
  onEdit?: () => void;
}

function Line({ lead, title, caption, onEdit }: LineProps) {
  const body = (
    <>
      {lead && <span className="w-24 shrink-0 font-display text-base [font-variation-settings:'SOFT'_100]">{lead}</span>}
      <span className="min-w-0 flex-1">
        <span className="type-body block text-ink">{title}</span>
        {caption && <span className="type-caption block">{caption}</span>}
      </span>
    </>
  );
  return (
    <li className="border-b border-line last:border-b-0">
      {onEdit ? (
        <button type="button" onClick={onEdit} className="flex min-h-[52px] w-full items-center gap-3 py-2.5 text-left">
          {body}
        </button>
      ) : (
        <div className="flex min-h-[52px] items-center gap-3 py-2.5">{body}</div>
      )}
    </li>
  );
}

function AddLine({ label, onAdd }: { label: string; onAdd: () => void }) {
  return (
    <li className="border-b border-line last:border-b-0">
      <button
        type="button"
        onClick={onAdd}
        className="type-body-s flex min-h-tap w-full items-center gap-2 py-2 text-left text-ink-muted"
      >
        <Icon name="plus" size={18} />
        {label}
      </button>
    </li>
  );
}

interface PlanSectionsProps {
  milestones?: Row[];
  weekly?: Row[];
  once?: Row[];
  metrics?: Row[];
  /** Before Start: dashed accent panels, lines editable. */
  proposal: boolean;
  onEdit?: (line: Row) => void;
  /** Before Start on the plan screen: "Add …" at the end of each section (P3-07). */
  onAdd?: (kind: LineKind) => void;
  /** Started: every first-week action has its task, so "already on your list" says nothing. */
  started?: boolean;
  /** The one-off section's heading; the goal page says "First week’s actions" (P3-08). */
  onceLabel?: string;
  /** Times in the week, by target id (P3-13): the caption leads with them. */
  slots?: Record<string, ShownSlot>;
  /** Tasks already done (the goal page): their one-off line says "done". */
  doneTaskIds?: ReadonlySet<string>;
}

export function PlanSections({
  milestones,
  weekly,
  once,
  metrics = [],
  proposal,
  onEdit,
  onAdd,
  started = false,
  onceLabel = "This week’s actions",
  doneTaskIds,
  slots = {},
}: PlanSectionsProps) {
  const metricOf = (t: Row) => metrics.find((m) => m.id === metaOf(t).metric_id);
  const today = dayKey();
  const edit = (line: Row) => (onEdit ? () => onEdit(line) : undefined);
  const shows = (rows: Row[] | undefined): rows is Row[] => rows !== undefined && (rows.length > 0 || !!onAdd);
  return (
    <div className="flex flex-col gap-5">
      {shows(milestones) && (
        <Section label="Monthly milestones" proposal={proposal}>
          {milestones.map((m) => (
            <Line key={m.id} lead={monthOf(metaOf(m).period_start)} title={String(m.title)} onEdit={edit(m)} />
          ))}
          {onAdd && <AddLine label="Add a milestone" onAdd={() => onAdd("milestone")} />}
        </Section>
      )}
      {shows(weekly) && (
        <Section label="Every week" proposal={proposal}>
          {weekly.map((t) => (
            <Line key={t.id} title={String(t.title)} caption={slots[t.id] ? slotCaption(t, slots[t.id]!, today) : weeklyCaption(t, metricOf(t))} onEdit={edit(t)} />
          ))}
          {onAdd && <AddLine label="Add something weekly" onAdd={() => onAdd("action")} />}
        </Section>
      )}
      {shows(once) && (
        <Section label={onceLabel} proposal={proposal}>
          {once.map((t) => {
            const m = metaOf(t);
            const done = typeof m.task_id === "string" && !!doneTaskIds?.has(m.task_id);
            const caption = [
              slots[t.id] ? slotCaption(t, slots[t.id]!, today) : duration(Number(m.est_minutes ?? 0)),
              m.task_id && !started ? "already on your list" : null,
              done ? "done" : null,
            ]
              .filter(Boolean)
              .join(" · ");
            return <Line key={t.id} title={String(t.title)} caption={caption} onEdit={edit(t)} />;
          })}
          {onAdd && <AddLine label="Add something for this week" onAdd={() => onAdd("once")} />}
        </Section>
      )}
    </div>
  );
}
