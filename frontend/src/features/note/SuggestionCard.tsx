/**
 * A suggested link (SCREENS §4.8 item 4, design-system.md §7 "Suggestion card"): the
 * companion's proposal, so it's dashed accent on the soft accent ground, with the companion
 * mark, "Suggested link · {target}", the reason in the companion's voice, and Keep /
 * Dismiss, styled as in the canvas mockups (the caption and Keep in the accent). Both work
 * offline (queued) and offer Undo (SCREENS §4.6).
 */

import { Link } from "@tanstack/react-router";

import { Button } from "../../components/Button";
import { CompanionMark } from "../../components/icons";
import type { Suggestion } from "../../lib/notes";
import { dismissWithUndo, keepWithUndo } from "./actions";

export function SuggestionCard({
  suggestion,
  onTitle,
}: {
  suggestion: Suggestion;
  /** In the graph, the title selects the node rather than opening its page. */
  onTitle?: (id: string) => void;
}) {
  const { edge, other } = suggestion;
  return (
    <article
      className="rounded-l border border-dashed border-accent bg-accent-soft px-4 py-3.5"
      aria-label={`Suggested link: ${String(other.title)}`}
    >
      <p className="type-caption flex items-start gap-1.5 font-semibold text-accent">
        <span className="-mt-0.5 shrink-0">
          <CompanionMark size={18} />
        </span>
        <span className="min-w-0">
          Suggested link ·{" "}
          {onTitle ? (
            <button
              type="button"
              className="text-left underline decoration-dotted underline-offset-4"
              onClick={() => onTitle(other.id)}
            >
              {String(other.title)}
            </button>
          ) : (
            <Link
              to="/note/$noteId"
              params={{ noteId: other.id }}
              className="underline decoration-dotted underline-offset-4"
            >
              {String(other.title)}
            </Link>
          )}
        </span>
      </p>
      {edge.reason ? <p className="type-companion mt-1.5 text-[1.0625rem]">{String(edge.reason)}</p> : null}
      <div className="mt-3 flex flex-wrap gap-2">
        <Button className="border-accent! text-accent!" onClick={() => void keepWithUndo(edge.id)}>
          Keep
        </Button>
        <Button variant="ghost" className="text-ink-muted" onClick={() => void dismissWithUndo(edge.id)}>
          Dismiss
        </Button>
      </div>
    </article>
  );
}
