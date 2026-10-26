/**
 * Edit mode (SCREENS §6.4): the body as a plain Markdown text area in the same type and
 * size as the rendered page, so nothing jumps. Typing `[[` opens a list of matching titles
 * (at most 6); choosing one puts the link in. Saves locally, debounced 1 s, and on leaving.
 */

import { useCallback, useEffect, useId, useRef, useState } from "react";

import { type Completion, completionAt, insertCompletion } from "../../lib/notes";
import { saveBody } from "./actions";

const SAVE_AFTER_MS = 1000;

interface NoteEditorProps {
  nodeId: string;
  initial: string;
  titles: string[];
}

export function NoteEditor({ nodeId, initial, titles }: NoteEditorProps) {
  const [body, setBody] = useState(initial);
  const [completion, setCompletion] = useState<Completion | null>(null);
  const [active, setActive] = useState(0);
  const area = useRef<HTMLTextAreaElement>(null);
  const pending = useRef<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const listId = useId();

  const flush = useCallback(() => {
    clearTimeout(timer.current);
    if (pending.current !== null) {
      const text = pending.current;
      pending.current = null;
      void saveBody(nodeId, text);
    }
  }, [nodeId]);

  useEffect(() => flush, [flush]); // leaving edit mode, or the page, saves at once

  useEffect(() => {
    const el = area.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [body]);

  const change = (text: string, caret: number) => {
    setBody(text);
    pending.current = text;
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, SAVE_AFTER_MS);
    const found = completionAt(text, caret, titles);
    setCompletion(found && found.matches.length > 0 ? found : null);
    setActive(0);
  };

  const choose = (title: string) => {
    const el = area.current;
    if (!completion || !el) return;
    const next = insertCompletion(body, completion, el.selectionStart, title);
    change(next.body, next.caret);
    setCompletion(null);
    requestAnimationFrame(() => {
      el.focus();
      el.setSelectionRange(next.caret, next.caret);
    });
  };

  return (
    <div className="relative">
      <label htmlFor={`${listId}-body`} className="sr-only">
        Note text
      </label>
      <textarea
        id={`${listId}-body`}
        ref={area}
        value={body}
        autoFocus
        rows={6}
        spellCheck
        className="type-journal block w-full resize-none overflow-hidden bg-transparent text-ink outline-none placeholder:text-ink-muted"
        placeholder="Write here. [[ links to another note."
        role="combobox"
        aria-expanded={completion !== null}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={completion ? `${listId}-${active}` : undefined}
        onChange={(e) => change(e.target.value, e.target.selectionStart)}
        onBlur={flush}
        onKeyDown={(e) => {
          if (!completion) return;
          if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            const step = e.key === "ArrowDown" ? 1 : -1;
            setActive((i) => (i + step + completion.matches.length) % completion.matches.length);
          } else if (e.key === "Enter" || e.key === "Tab") {
            e.preventDefault();
            choose(completion.matches[active]!);
          } else if (e.key === "Escape") {
            setCompletion(null);
          }
        }}
      />
      {completion && (
        <ul
          id={listId}
          role="listbox"
          aria-label="Link to a note"
          className="mt-2 overflow-hidden rounded-l bg-surface-solid shadow-e1"
        >
          {completion.matches.map((title, i) => (
            <li
              key={title}
              id={`${listId}-${i}`}
              role="option"
              aria-selected={i === active}
              className={`type-body flex min-h-tap cursor-pointer items-center px-4 ${i === active ? "bg-surface font-semibold" : ""}`}
              onMouseDown={(e) => {
                e.preventDefault(); // keep the text area's focus and caret
                choose(title);
              }}
            >
              {title}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
