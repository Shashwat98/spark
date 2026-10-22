import type { ReactNode } from "react";

import { Illustration, type IllustrationName } from "./Illustrations";

interface EmptyStateProps {
  illustration: IllustrationName;
  title: string;
  body: ReactNode;
  /** One secondary button, if any. */
  action?: ReactNode;
}

/**
 * Empty state (design-system.md §7): one line drawing in the planet vocabulary, one
 * Fraunces 24 line, one Commissioner 14 line, at most one secondary button.
 */
export function EmptyState({ illustration, title, body, action }: EmptyStateProps) {
  return (
    <section className="flex flex-col items-start py-6">
      <Illustration name={illustration} className="h-auto w-full max-w-[300px] text-ink" />
      <h2 className="type-heading mt-6">{title}</h2>
      <p className="type-body-s mt-2 max-w-[34ch] text-ink-muted">{body}</p>
      {action && <div className="mt-5">{action}</div>}
    </section>
  );
}
