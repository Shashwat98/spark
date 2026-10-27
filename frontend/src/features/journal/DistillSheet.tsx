/**
 * Distill to brain (P2-20, SCREENS §9.4, D-086): the sheet of proposals for an entry.
 *
 * - "{Three} things worth keeping from tonight.", then 0–5 cards (dashed accent): type ·
 *   "links to {items}", the title, one line, and Keep / Edit / Drop. Edit opens the title,
 *   the line, note or idea, and the links inline, then Keep.
 * - Footer: Done, and Keep all {n} (counts what's left). Toasts "Kept {n} · Undo" and
 *   "Dropped · Undo".
 * - While the laptop is reading the entry: a "…" line; offline, it says it waits for the
 *   laptop. Answered with nothing: "Nothing new to keep from this one. That's fine."
 *
 * Everything here works offline: proposals are on the device, and decisions sync later.
 */

import { useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { CompanionMark, Icon } from "../../components/icons";
import { TextArea, TextField } from "../../components/Input";
import { NodeShape } from "../../components/NodeShape";
import { Sheet } from "../../components/Sheet";
import { laptopUnavailableReason } from "../../lib/connection";
import type { SyncRow } from "../../lib/db";
import {
  type DistillState,
  type Proposal,
  type ProposalEdits,
  dropWithUndo,
  keepWithUndo,
  proposalsLine,
} from "../../lib/distill";

const ACCENT_OUTLINE = "border-accent! text-accent!";
const TYPE_LABEL = { note: "Note", idea: "Idea" } as const;

function linksLine(p: Proposal, unlinked: string[] = []): string {
  const titles = p.links.filter((l) => !unlinked.includes(l.node.id)).map((l) => String(l.node.title));
  return titles.length ? `links to ${titles.join(", ")}` : "links to this entry";
}

function ProposalCard({ proposal }: { proposal: Proposal }) {
  const [editing, setEditing] = useState(false);
  const [edits, setEdits] = useState<Required<ProposalEdits>>({
    type: proposal.node.type === "idea" ? "idea" : "note",
    title: String(proposal.node.title),
    body: String(proposal.node.body ?? ""),
    unlinked: [],
  });
  const type = editing ? edits.type : proposal.node.type === "idea" ? "idea" : "note";

  return (
    <li className="rounded-l border border-dashed border-accent bg-accent-soft px-4 py-3.5">
      <p className="type-caption flex items-center gap-1.5 text-accent">
        <NodeShape type={type} size={14} />
        {TYPE_LABEL[type]} · {linksLine(proposal, edits.unlinked)}
      </p>
      {editing ? (
        <div className="mt-3 flex flex-col gap-3">
          <ChipGroup label="Keep it as">
            {(["note", "idea"] as const).map((t) => (
              <Chip key={t} selected={edits.type === t} onClick={() => setEdits({ ...edits, type: t })}>
                {TYPE_LABEL[t]}
              </Chip>
            ))}
          </ChipGroup>
          <TextField label="Title" value={edits.title} maxLength={120} onChange={(e) => setEdits({ ...edits, title: e.target.value })} />
          <TextArea label="In a line" value={edits.body} rows={2} onChange={(e) => setEdits({ ...edits, body: e.target.value })} />
          {proposal.links.length > 0 && (
            <ul aria-label="Links" className="flex flex-wrap gap-2">
              {proposal.links
                .filter((l) => !edits.unlinked.includes(l.node.id))
                .map((l) => (
                  <li key={l.node.id}>
                    <Chip
                      aria-label={`Remove the link to ${String(l.node.title)}`}
                      onClick={() => setEdits({ ...edits, unlinked: [...edits.unlinked, l.node.id] })}
                    >
                      {String(l.node.title)}
                      <Icon name="close" size={16} className="ml-1" />
                    </Chip>
                  </li>
                ))}
            </ul>
          )}
          <div className="flex flex-wrap gap-2">
            <Button className={ACCENT_OUTLINE} disabled={!edits.title.trim()} onClick={() => void keepWithUndo([proposal], edits)}>
              Keep
            </Button>
            <Button variant="ghost" onClick={() => setEditing(false)}>
              Cancel
            </Button>
          </div>
        </div>
      ) : (
        <>
          <p className="distill-title mt-1.5 text-ink">{String(proposal.node.title)}</p>
          {proposal.node.body ? <p className="type-body-s mt-0.5 text-ink">{String(proposal.node.body)}</p> : null}
          <div className="mt-3 flex flex-wrap gap-2">
            <Button className={ACCENT_OUTLINE} onClick={() => void keepWithUndo([proposal])}>
              Keep
            </Button>
            <Button variant="ghost" onClick={() => setEditing(true)}>
              Edit
            </Button>
            <Button variant="ghost" onClick={() => void dropWithUndo(proposal)}>
              Drop
            </Button>
          </div>
        </>
      )}
    </li>
  );
}

interface DistillSheetProps {
  open: boolean;
  onClose: () => void;
  entry: SyncRow;
  state: DistillState;
}

export function DistillSheet({ open, onClose, entry, state }: DistillSheetProps) {
  const offline = laptopUnavailableReason(useConnection());
  const { proposals, pending, kept } = state;
  const line = proposals.length > 0 ? proposalsLine(proposals.length, entry.created_at) : null;

  return (
    <Sheet
      open={open}
      onClose={onClose}
      title="Distill to brain"
      footer={
        <div className="flex items-center justify-between gap-3">
          <Button variant="ghost" onClick={onClose}>
            Done
          </Button>
          {proposals.length > 0 && (
            <Button variant="primary" onClick={() => void keepWithUndo(proposals).then(onClose)}>
              Keep all {proposals.length}
            </Button>
          )}
        </div>
      }
    >
      <div className="flex gap-2">
        <span className="mt-1 shrink-0 text-accent">
          <CompanionMark size={20} />
        </span>
        <p className="type-companion" aria-live="polite">
          {line ??
            (pending
              ? offline
                ? "I’ll distill this when the laptop’s back."
                : "Reading this entry…"
              : kept > 0
                ? "Done. What you kept is in your brain now."
                : "Nothing new to keep from this one. That’s fine.")}
        </p>
      </div>
      {proposals.length > 0 && (
        <ul aria-label="Proposals" className="mt-4 flex flex-col gap-3">
          {proposals.map((p) => (
            <ProposalCard key={p.node.id} proposal={p} />
          ))}
        </ul>
      )}
    </Sheet>
  );
}
