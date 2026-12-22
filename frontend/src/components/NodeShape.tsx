/**
 * A node's type as its outline shape (design-system.md §7 "Brain graph node vocabulary",
 * SCREENS §4.4): idea a circle, note a rounded square, paper / source a folded-corner
 * square, topic a small planet, goal a diamond, journal entry a circle with an inner dot.
 * One even stroke, no fill. Used small in captions and rows (P2-14); the graph draws the
 * same shapes (P2-15).
 */

interface NodeShapeProps {
  type: string;
  size?: number;
  className?: string;
}

function shape(type: string) {
  switch (type) {
    case "idea":
      return <circle cx="12" cy="12" r="8" />;
    case "source":
      return <path d="M5 4h10l4 4v12H5z M15 4v4h4" />;
    case "topic":
      return (
        <>
          <circle cx="12" cy="12" r="8" />
          <path d="M4.6 14.5c4.6-2.2 10.2-2.2 14.8 0" />
        </>
      );
    case "goal":
    case "milestone":
      return <path d="M12 3.5 20.5 12 12 20.5 3.5 12z" />;
    case "journal_entry":
      return (
        <>
          <circle cx="12" cy="12" r="8" />
          <circle cx="12" cy="12" r="1.4" />
        </>
      );
    default: // note, person and the rest
      return <rect x="4.5" y="4.5" width="15" height="15" rx="3.5" />;
  }
}

export function NodeShape({ type, size = 16, className = "" }: NodeShapeProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className={`inline-block shrink-0 ${className}`}
    >
      {shape(type)}
    </svg>
  );
}
