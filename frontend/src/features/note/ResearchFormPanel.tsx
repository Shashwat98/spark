/**
 * An idea's research form (SCREENS §4.8 item 3, §6.5; D-078). Spark's form is a suggestion,
 * so it's dashed accent and titled "Research form · written by Spark"; once the person
 * edits it, it's theirs: solid, no label. Collapsed by default on phones, open on desktop.
 *
 * - Edit: core question, terms, subfields and search queries; saved on the device and
 *   synced, after which the laptop rebuilds its chunk and radar queries.
 * - Regenerate: asks the laptop for a new form from Spark (a synced flag, Undo for 5 s).
 *   It needs the laptop and its AI, so it's disabled with the reason otherwise.
 * - No form yet: "Spark will write a research form when the laptop's back" offline; online
 *   the status pill shows the AI working.
 */

import { useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { CompanionMark } from "../../components/icons";
import { TextArea, TextField } from "../../components/Input";
import { aiUnavailableReason } from "../../lib/connection";
import type { SyncRow } from "../../lib/db";
import {
  type ResearchForm,
  editResearchForm,
  isSparks,
  newFormRequested,
  requestNewResearchForm,
  researchFormOf,
} from "../../lib/researchForm";
import { showToast } from "../../lib/toast";

const DESKTOP = "(min-width: 1024px)";

function list(text: string): string[] {
  return text
    .split(/[,\n]/)
    .map((s) => s.trim())
    .filter(Boolean);
}

function Editor({ nodeId, form, onDone }: { nodeId: string; form: ResearchForm; onDone: () => void }) {
  const [question, setQuestion] = useState(form.core_question);
  const [terms, setTerms] = useState(form.terms.join(", "));
  const [subfields, setSubfields] = useState(form.subfields.join(", "));
  const [queries, setQueries] = useState(form.queries.join("\n"));
  return (
    <form
      className="mt-3 space-y-3"
      onSubmit={async (e) => {
        e.preventDefault();
        if (!question.trim()) return;
        await editResearchForm(nodeId, {
          core_question: question,
          terms: list(terms),
          subfields: list(subfields),
          queries: queries.split("\n").map((q) => q.trim()).filter(Boolean),
        });
        showToast("Saved");
        onDone();
      }}
    >
      <TextArea label="Core question" value={question} rows={3} onChange={(e) => setQuestion(e.target.value)} />
      <TextField label="Technical terms, separated by commas" value={terms} onChange={(e) => setTerms(e.target.value)} />
      <TextField label="Subfields, separated by commas" value={subfields} onChange={(e) => setSubfields(e.target.value)} />
      <TextArea
        label="Search queries for the radar, one per line"
        value={queries}
        rows={3}
        onChange={(e) => setQueries(e.target.value)}
      />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" disabled={!question.trim()}>
          Save
        </Button>
        <Button variant="ghost" onClick={onDone}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

export function ResearchFormPanel({ node }: { node: SyncRow }) {
  const connection = useConnection();
  const form = researchFormOf(node);
  const [open, setOpen] = useState(() => typeof window !== "undefined" && window.matchMedia?.(DESKTOP).matches);
  const [editing, setEditing] = useState(false);
  const blocked = aiUnavailableReason(connection);
  const requested = newFormRequested(node);

  if (!form) {
    return (
      <p className="type-meta">
        {connection.laptopReachable === false
          ? "Spark will write a research form when the laptop’s back"
          : "Spark is writing a research form for this idea."}
      </p>
    );
  }

  const sparks = isSparks(form);
  const regenerate = async () => {
    await requestNewResearchForm(node.id, true);
    showToast("Spark will write a new one", () => void requestNewResearchForm(node.id, false));
  };

  return (
    <section
      aria-label="Research form"
      className={`rounded-l px-4 py-3.5 ${sparks ? "border border-dashed border-accent bg-accent-soft" : "bg-surface"}`}
    >
      <button
        type="button"
        className="flex min-h-tap w-full items-center justify-between gap-3 text-left"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
      >
        {sparks ? (
          <span className="type-caption flex items-center gap-1.5 font-semibold text-accent">
            <CompanionMark size={18} />
            Research form · written by Spark
          </span>
        ) : (
          <span className="type-title">Research form</span>
        )}
        <span className="type-caption shrink-0">{open ? "Hide" : "Show"}</span>
      </button>
      {open && !editing && (
        <div className="mt-2 space-y-3">
          <div>
            <p className="type-caption">Core question</p>
            <p className={sparks ? "type-companion" : "type-body"}>{form.core_question}</p>
          </div>
          {form.terms.length > 0 && (
            <div>
              <p className="type-caption mb-1">Technical terms</p>
              <ul className="flex flex-wrap gap-1.5" aria-label="Technical terms">
                {form.terms.map((term) => (
                  <li key={term} className="type-body-s rounded-full border border-line-strong px-3 py-1">
                    {term}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {form.subfields.length > 0 && (
            <div>
              <p className="type-caption">Subfields</p>
              <p className="type-body-s">{form.subfields.join(" · ")}</p>
            </div>
          )}
          {requested && <p className="type-meta">Spark will write a new one when the laptop reads this.</p>}
          <div className="flex flex-wrap items-center gap-2">
            <Button onClick={() => setEditing(true)}>Edit</Button>
            <Button
              variant="ghost"
              disabled={Boolean(blocked) || requested}
              className={blocked ? "border border-dashed border-line-strong text-ink-dim" : ""}
              onClick={() => void regenerate()}
            >
              Regenerate
            </Button>
            {blocked && <span className="type-caption">{blocked}</span>}
          </div>
        </div>
      )}
      {open && editing && <Editor nodeId={node.id} form={form} onDone={() => setEditing(false)} />}
    </section>
  );
}
