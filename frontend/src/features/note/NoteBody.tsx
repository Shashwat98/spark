/**
 * A note's body, rendered (SCREENS §6.2 item 4, §6.3): Markdown in the journal type, with
 * `[[wikilinks]]` drawn as links. Resolved ones are ink with a dotted underline and open
 * that page; unresolved ones are muted with a dashed underline and, when tapped, make an
 * empty note with that title and open it in Edit (D-066). Raw HTML is never rendered.
 */

import { Link, useNavigate } from "@tanstack/react-router";
import type { ReactNode } from "react";
import Markdown, { type Components, defaultUrlTransform } from "react-markdown";

import { WIKILINK_SCHEME, normaliseTitle, withWikilinkHrefs } from "../../lib/wikilinks";
import { createNoteTitled } from "./actions";

const RESOLVED = "text-ink underline decoration-dotted underline-offset-4";
const UNRESOLVED = "text-ink-muted underline decoration-dashed underline-offset-4";

function WikiLink({ title, children, resolved }: { title: string; children: ReactNode; resolved: Map<string, string> }) {
  const navigate = useNavigate();
  const target = resolved.get(normaliseTitle(title));
  if (target) {
    return (
      <Link to="/note/$noteId" params={{ noteId: target }} className={RESOLVED}>
        {children}
      </Link>
    );
  }
  return (
    <button
      type="button"
      className={`${UNRESOLVED} inline cursor-pointer text-left`}
      title="No page yet. Tap to create it"
      onClick={async () => {
        const note = await createNoteTitled(title);
        await navigate({ to: "/note/$noteId", params: { noteId: note.id }, search: { edit: 1 } });
      }}
    >
      {children}
    </button>
  );
}

function components(resolved: Map<string, string>): Components {
  return {
    a: ({ href, children }) =>
      href?.startsWith(WIKILINK_SCHEME) ? (
        <WikiLink title={decodeURIComponent(href.slice(WIKILINK_SCHEME.length))} resolved={resolved}>
          {children}
        </WikiLink>
      ) : (
        <a href={href} target="_blank" rel="noopener noreferrer" className={RESOLVED}>
          {children}
        </a>
      ),
    h1: ({ children }) => <h2 className="type-heading mb-3 mt-6 first:mt-0">{children}</h2>,
    h2: ({ children }) => <h3 className="type-heading mb-3 mt-6 first:mt-0">{children}</h3>,
    h3: ({ children }) => <h4 className="type-title mb-2 mt-5 first:mt-0">{children}</h4>,
    p: ({ children }) => <p className="mb-4 last:mb-0">{children}</p>,
    ul: ({ children }) => <ul className="mb-4 list-disc pl-6 last:mb-0">{children}</ul>,
    ol: ({ children }) => <ol className="mb-4 list-decimal pl-6 last:mb-0">{children}</ol>,
    blockquote: ({ children }) => (
      <blockquote className="mb-4 border-l border-line-strong pl-4 text-ink-muted">{children}</blockquote>
    ),
    code: ({ children }) => <code className="type-body-s rounded-s bg-surface px-1">{children}</code>,
    pre: ({ children }) => (
      <pre className="mb-4 overflow-x-auto rounded-l bg-surface px-4 py-3.5 [&_code]:bg-transparent [&_code]:p-0">
        {children}
      </pre>
    ),
    hr: () => <hr className="my-6 border-line" />,
    img: ({ alt }) => <span className="text-ink-muted">{alt}</span>, // images stay offline-safe text
  };
}

const urlTransform = (url: string) => (url.startsWith(WIKILINK_SCHEME) ? url : defaultUrlTransform(url));

export function NoteBody({ body, resolved }: { body: string; resolved: Map<string, string> }) {
  return (
    <div className="type-journal break-words">
      <Markdown components={components(resolved)} urlTransform={urlTransform}>
        {withWikilinkHrefs(body)}
      </Markdown>
    </div>
  );
}
