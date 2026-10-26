/**
 * An idea's research form on the device (P2-12, D-078). Spark writes it on the laptop
 * (`metadata.research_form`, `written_by: "spark"`) and it syncs down, so the note page
 * and the graph panel can show it offline (SCREENS §4.8, §6.5; built in P2-14/P2-15).
 *
 * Editing it here makes it the person's: it's saved with `written_by: "you"`, works
 * offline, and once synced the laptop rebuilds the form's chunk and radar queries from
 * it. Spark never replaces a form the person edited.
 */

import { type SparkDB, type SyncRow, getDB } from "./db";
import { update } from "./repo";

export interface ResearchFormFields {
  core_question: string;
  terms: string[];
  subfields: string[];
  queries: string[];
}

export interface ResearchForm extends ResearchFormFields {
  written_by: "spark" | "you";
  /** When Spark wrote it or the person last edited it. */
  at?: string;
  /** Spark's only: which prompt and model wrote it. */
  prompt?: string;
  model?: string;
}

/** The node's research form, if it has one. */
export function researchFormOf(node: SyncRow | undefined): ResearchForm | null {
  const metadata = node?.metadata as Record<string, unknown> | undefined;
  const form = metadata?.research_form as ResearchForm | undefined;
  return form && typeof form.core_question === "string" ? form : null;
}

/** "Research form · written by Spark" until the person edits it (SCREENS §4.8). */
export function isSparks(form: ResearchForm): boolean {
  return form.written_by === "spark";
}

function tidy(items: string[]): string[] {
  const seen = new Set<string>();
  return items
    .map((item) => item.trim())
    .filter((item) => item && !seen.has(item.toLowerCase()) && seen.add(item.toLowerCase()));
}

/** Save the person's edit of an idea's research form, locally first. */
export async function editResearchForm(
  nodeId: string,
  fields: ResearchFormFields,
  db: SparkDB = getDB(),
): Promise<SyncRow> {
  const node = await db.nodes.get(nodeId);
  if (!node) throw new Error(`Node ${nodeId} isn't on this device`);
  const form: ResearchForm = {
    core_question: fields.core_question.trim(),
    terms: tidy(fields.terms),
    subfields: tidy(fields.subfields),
    queries: tidy(fields.queries),
    written_by: "you",
    at: new Date().toISOString(),
  };
  const metadata = { ...((node.metadata as Record<string, unknown> | undefined) ?? {}), research_form: form };
  return update("nodes", nodeId, { metadata }, db);
}

/**
 * "Regenerate" (SCREENS §6.5): ask the laptop for a new form from Spark, even over the
 * person's own. It's a flag in the node's metadata that syncs; the laptop writes the new
 * form and drops the flag. Undo sets it back to false before it's acted on.
 */
export async function requestNewResearchForm(
  nodeId: string,
  requested: boolean,
  db: SparkDB = getDB(),
): Promise<SyncRow> {
  const node = await db.nodes.get(nodeId);
  if (!node) throw new Error(`Node ${nodeId} isn't on this device`);
  const metadata = { ...((node.metadata as Record<string, unknown> | undefined) ?? {}) };
  metadata.research_form_requested = requested;
  return update("nodes", nodeId, { metadata }, db);
}

/** Has Regenerate been asked for and not yet answered? */
export function newFormRequested(node: SyncRow | undefined): boolean {
  return Boolean((node?.metadata as Record<string, unknown> | undefined)?.research_form_requested);
}
