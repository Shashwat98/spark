/**
 * A suggested link (SCREENS §4.8 item 4, design-system.md §7 "Suggestion card"): the
 * companion's proposal, so it's dashed accent on the soft accent ground, with the companion
 * mark, "Suggested link · {target}", the reason in the companion's voice, and Keep /
 * Dismiss. Both work offline (queued) and offer Undo (SCREENS §4.6).
 */

import { Link } from "@tanstack/react-router";

import { Button } from "../../components/Button";
import { CompanionMark } from "../../components/icons";
import { dismissSuggestion, keepSuggestion, restoreSuggestion } from "../../lib/links";
import type { Suggestion } from "../../lib/notes";
import { showToast } from "../../lib/toast";

export function SuggestionCard({ suggestion }: { suggestion: Suggestion }) {
  const { edge, other } = suggestion;
  const undo = () => void restoreSuggestion(edge.id);
  return (
    <article
      className="rounded-l border border-dashed border-accent bg-accent-soft px-4 py-3.5"
      aria-label={`Suggested link: ${String(other.title)}`}
    >
      <div className="flex items-start gap-2">
        <span className="mt-0.5 text-accent">
          <CompanionMark />
        </span>
        <div className="min-w-0 flex-1">
          <p className="type-meta">
            Suggested link ·{" "}
            <Link to="/note/$noteId" params={{ noteId: other.id }} className="text-ink underline underline-offset-4">
              {String(other.title)}
            </Link>
          </p>
          {edge.reason ? <p className="type-companion mt-1">{String(edge.reason)}</p> : null}
        </div>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button
          onClick={async () => {
            await keepSuggestion(edge.id);
            showToast("Linked", undo);
          }}
        >
          Keep
        </Button>
        <Button
          variant="ghost"
          onClick={async () => {
            await dismissSuggestion(edge.id);
            showToast("Dismissed", undo);
          }}
        >
          Dismiss
        </Button>
      </div>
    </article>
  );
}
