/**
 * Capture rules on the device, mirroring backend/app/services/nodes.py (D-043) so a node
 * looks the same here before it syncs as after: the title from the first line, the URL
 * check, and what can be told from a URL alone. The laptop recomputes `metadata` anyway.
 * Plus the share pre-fill from SCREENS.md §3.4.
 */

export const TITLE_LENGTH = 120;

export type CaptureType = "thought" | "link" | "pdf" | "quick_log" | "task";

export const CAPTURE_TYPES: readonly { type: CaptureType; label: string }[] = [
  { type: "thought", label: "Thought" },
  { type: "link", label: "Link" },
  { type: "pdf", label: "PDF" },
  { type: "quick_log", label: "Quick log" },
  { type: "task", label: "Task" },
];

/** The body's first non-empty line (without a heading mark), or the URL (nodes.py `derive_title`). */
export function deriveTitle(body: string | null, sourceUrl: string | null): string {
  for (const line of (body ?? "").split(/\r?\n/)) {
    const text = line.trim().replace(/^#+/, "").trim();
    if (text) return text.length <= TITLE_LENGTH ? text : `${text.slice(0, TITLE_LENGTH - 1)}…`;
  }
  return (sourceUrl ?? "").slice(0, TITLE_LENGTH);
}

/** A full http(s) address, or null. "example.com/x" gets https:// in front. */
export function normaliseUrl(text: string): string | null {
  const raw = text.trim();
  if (!raw || /\s/.test(raw)) return null;
  const withScheme = /^[a-z][a-z0-9+.-]*:/i.test(raw) ? raw : /^[^/]+\.[^/]+/.test(raw) ? `https://${raw}` : raw;
  try {
    const url = new URL(withScheme);
    return (url.protocol === "http:" || url.protocol === "https:") && url.hostname.includes(".") ? withScheme : null;
  } catch {
    return null;
  }
}

const hostOf = (url: string) => new URL(url).hostname.toLowerCase().replace(/^www\./, "").replace(/^m\./, "");

/** A PDF's title: its file name without ".pdf" (SCREENS.md §3.4). */
export function fileTitle(name: string): string {
  const title = name.replace(/\.pdf$/i, "").trim() || name;
  return title.length <= TITLE_LENGTH ? title : `${title.slice(0, TITLE_LENGTH - 1)}…`;
}

/** Whether a link has a PDF to save (an arXiv paper or a .pdf address), from the URL alone. */
export function linkHasPdf(url: string): boolean {
  const meta = linkMetadata(url);
  return meta.kind === "pdf" || (meta.kind === "paper" && "arxiv_id" in meta);
}

/** What the URL alone says (nodes.py `linkcapture_metadata`). */
export function linkMetadata(url: string): Record<string, unknown> {
  const host = hostOf(url);
  const path = new URL(url).pathname;
  if (["youtube.com", "youtu.be", "music.youtube.com"].includes(host)) return { kind: "video" };
  if (host === "arxiv.org" || host === "export.arxiv.org") {
    const match = /\/(?:abs|pdf)\/([^/?#]+?)(?:v\d+)?(?:\.pdf)?\/?$/.exec(path);
    return match ? { kind: "paper", arxiv_id: match[1] } : { kind: "paper" };
  }
  if (path.toLowerCase().endsWith(".pdf")) return { kind: "pdf" };
  return { kind: "web" };
}

// ---------------------------------------------------------------- share pre-fill (§3.4)

export interface SharedData {
  title?: string;
  text?: string;
  url?: string;
  files?: { name: string; type: string; size: number }[];
}

/** A PDF in the capture sheet: its name, size and page count (null when unknown). */
export interface DraftFile {
  name: string;
  size: number;
  pages: number | null;
}

export interface Prefill {
  type: CaptureType;
  main: string;
  note: string;
  title: string | null;
  /** "Shared from YouTube", shown above the sheet's title. */
  source: string;
  fileName?: string;
  /** The shared PDF, once it's kept on the device (openers.ts). */
  file?: DraftFile;
}

const URL_IN_TEXT = /https?:\/\/[^\s<>"]+/i;

/** Where a share came from, for "Shared from {domain or app}". */
function sourceName(url: string): string {
  const host = hostOf(url);
  if (host === "youtu.be" || host.endsWith("youtube.com")) return "YouTube";
  return host;
}

export function prefillFromShare(shared: SharedData): Prefill {
  const title = shared.title?.trim() || null;
  const text = shared.text?.trim() ?? "";
  const pdf = shared.files?.find((f) => f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf"));
  if (pdf) {
    return { type: "pdf", main: "", note: "", title: fileTitle(pdf.name), source: "Shared with Spark", fileName: pdf.name };
  }
  // Android apps often put the link inside the text rather than in `url`.
  const url = normaliseUrl(shared.url ?? "") ?? normaliseUrl(URL_IN_TEXT.exec(text)?.[0] ?? "");
  if (url) {
    const note = text.replace(URL_IN_TEXT, "").trim();
    return { type: "link", main: url, note: note === title ? "" : note, title, source: `Shared from ${sourceName(url)}` };
  }
  const body = [title, text].filter(Boolean).join("\n");
  return { type: "thought", main: body, note: "", title: null, source: "Shared with Spark" };
}
