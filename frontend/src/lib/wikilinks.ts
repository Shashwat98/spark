/**
 * `[[wikilinks]]` on the device (P2-06, D-072), mirroring backend/app/services/wikilinks.py
 * so the phone derives the same `mentions` edges offline that the laptop derives later:
 * same parsing, same resolution, same ids (UUIDv5 of source and target), same times (the
 * save that caused them). `wikilinks.cases.json` holds cases both sides are tested on.
 *
 * Note pages (P2-14) call `afterNodeSaved` after saving a node through the repository.
 */

import { type SparkDB, type SyncRow, getDB } from "./db";
import { deviceName, putDerived } from "./repo";

/** Fixed: changing it would give every existing mention a new id. Same as the backend. */
export const MENTIONS_NAMESPACE = "6f1d3c52-8a4e-4c0b-9b7e-2f5a1d0c9e31";

const FENCE = /^(```|~~~)[\s\S]*?^\1[^\n]*$/gm;
const CODE_SPAN = /(`+)(?:(?!\1)[\s\S])+?\1/g;
const LINK = /\[\[([^[\]|#\n]+)(?:#[^[\]|\n]*)?(?:\|[^[\]\n]*)?\]\]/g;
const SPACE = /\s+/g;

/** Comparable form of a title: NFC, spacing collapsed, lower case. */
export function normaliseTitle(title: string): string {
  return title.normalize("NFC").replace(SPACE, " ").trim().toLowerCase();
}

/** The titles linked in a body, as written, first occurrence of each, in order. */
export function parseWikilinks(body: string | null | undefined): string[] {
  if (!body) return [];
  const text = body.replace(FENCE, "").replace(CODE_SPAN, "");
  const seen = new Set<string>();
  const titles: string[] = [];
  for (const match of text.matchAll(LINK)) {
    const title = match[1]!.replace(SPACE, " ").trim();
    const key = normaliseTitle(title);
    if (key && !seen.has(key)) {
      seen.add(key);
      titles.push(title);
    }
  }
  return titles;
}

export const WIKILINK_SCHEME = "wikilink:";
const RENDER_LINK = /\[\[([^[\]|#\n]+)(?:#[^[\]|\n]*)?(?:\|([^[\]\n]*))?\]\]/g;

/**
 * The body as Markdown a renderer understands (P2-14): each `[[Title]]`, `[[Title|label]]`
 * or `[[Title#Section]]` outside code becomes `[label](wikilink:Title)`, so the page can
 * draw it as a resolved or an unresolved link. Code is left exactly as written.
 */
export function withWikilinkHrefs(body: string): string {
  const code: [number, number][] = [];
  for (const pattern of [FENCE, CODE_SPAN]) {
    for (const m of body.matchAll(new RegExp(pattern.source, pattern.flags))) {
      code.push([m.index, m.index + m[0].length]);
    }
  }
  const inCode = (at: number) => code.some(([start, end]) => at >= start && at < end);
  return body.replace(RENDER_LINK, (whole, title: string, label: string | undefined, at: number) => {
    if (inCode(at)) return whole;
    const shown = (label?.trim() || title.trim()).replace(/[[\]]/g, "");
    return `[${shown}](${WIKILINK_SCHEME}${encodeURIComponent(title.replace(SPACE, " ").trim())})`;
  });
}

function uuidBytes(uuid: string): Uint8Array {
  const hex = uuid.replace(/-/g, "");
  return Uint8Array.from({ length: 16 }, (_, i) => parseInt(hex.slice(i * 2, i * 2 + 2), 16));
}

/** RFC 4122 version 5 (SHA-1) UUID, as Python's uuid.uuid5. */
export async function uuidv5(name: string, namespace: string): Promise<string> {
  const nameBytes = new TextEncoder().encode(name);
  const data = new Uint8Array(16 + nameBytes.length);
  data.set(uuidBytes(namespace));
  data.set(nameBytes, 16);
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-1", data)).slice(0, 16);
  hash[6] = (hash[6]! & 0x0f) | 0x50;
  hash[8] = (hash[8]! & 0x3f) | 0x80;
  const hex = Array.from(hash, (b) => b.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

export function mentionEdgeId(src: string, dst: string): Promise<string> {
  return uuidv5(`${src.toLowerCase()}>${dst.toLowerCase()}`, MENTIONS_NAMESPACE);
}

const linkable = (node: SyncRow) => !node.deleted_at && node.status !== "suggested";
const later = (a: string, b: string) => (Date.parse(a) >= Date.parse(b) ? a : b);

/** Normalised title → the node it links to: the oldest live one with that title. */
export async function resolveTitles(
  db: SparkDB,
  titles: string[],
  exclude: string,
): Promise<Map<string, string>> {
  const wanted = new Set(titles.map(normaliseTitle).filter(Boolean));
  const found = new Map<string, string>();
  if (wanted.size === 0) return found;
  const candidates = (await db.nodes.toArray())
    .filter((n) => linkable(n) && n.id !== exclude)
    .sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at) || a.id.localeCompare(b.id));
  for (const node of candidates) {
    const key = normaliseTitle(String(node.title ?? ""));
    if (wanted.has(key) && !found.has(key)) found.set(key, node.id);
  }
  return found;
}

/** Make a node's mentions match its body, stamped `at` (the save that caused it). */
export async function relink(nodeId: string, at: string, db: SparkDB = getDB()): Promise<void> {
  const node = await db.nodes.get(nodeId);
  if (!node) return;
  const titles = linkable(node) ? parseWikilinks(node.body as string | null) : [];
  const targets = await resolveTitles(db, titles, nodeId);
  const wanted = new Map<string, string>();
  for (const dst of new Set(targets.values())) wanted.set(await mentionEdgeId(nodeId, dst), dst);

  const current = new Map(
    (await db.edges.where("src").equals(nodeId).toArray())
      .filter((e) => e.type === "mentions")
      .map((e) => [e.id, e] as const),
  );
  const origin = (node.origin_device as string | undefined) ?? (await deviceName(db));
  for (const [id, dst] of wanted) {
    const edge = current.get(id);
    if (!edge) {
      await putDerived(
        "edges",
        {
          id,
          src: nodeId,
          dst,
          type: "mentions",
          status: "manual",
          created_at: at,
          updated_at: at,
          deleted_at: null,
          origin_device: origin,
        },
        db,
      );
    } else if (edge.deleted_at) {
      await putDerived("edges", { ...edge, deleted_at: null, updated_at: later(at, edge.updated_at) }, db);
    }
  }
  for (const [id, edge] of current) {
    if (!wanted.has(id) && !edge.deleted_at) {
      const when = later(at, edge.updated_at);
      await putDerived("edges", { ...edge, deleted_at: when, updated_at: when }, db);
    }
  }
}

/**
 * Keep every mention right after a node is created, edited, renamed or deleted, as the
 * laptop does (`after_node_saved`): its own links, and the notes whose links may now
 * point to it or away from it.
 */
export async function afterNodeSaved(
  nodeId: string,
  change: { created?: boolean; changed?: string[] },
  db: SparkDB = getDB(),
): Promise<void> {
  const node = await db.nodes.get(nodeId);
  if (!node) return;
  const changed = new Set(change.changed ?? []);
  const at = node.updated_at;
  if (change.created || ["body", "deleted_at", "status"].some((f) => changed.has(f))) {
    await relink(nodeId, at, db);
  }
  if (!change.created && !["title", "deleted_at", "status"].some((f) => changed.has(f))) return;
  const key = normaliseTitle(String(node.title ?? ""));
  const pointingHere = new Set(
    (await db.edges.where("dst").equals(nodeId).toArray())
      .filter((e) => e.type === "mentions" && !e.deleted_at)
      .map((e) => e.src as string),
  );
  const others = (await db.nodes.toArray()).filter(
    (n) =>
      !n.deleted_at &&
      n.id !== nodeId &&
      (pointingHere.has(n.id) || parseWikilinks(n.body as string | null).some((t) => normaliseTitle(t) === key)),
  );
  for (const other of others) await relink(other.id, at, db);
}
