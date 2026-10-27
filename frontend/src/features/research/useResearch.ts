/** The research matches on the device, live (P2-16): for the feed and the Brain's chip. */

import { useLiveQuery } from "dexie-react-hooks";

import { getDB } from "../../lib/db";
import { type ResearchMatch, researchMatches } from "../../lib/research";

export function useResearchMatches(): { matches: ResearchMatch[]; ideas: number } | undefined {
  return useLiveQuery(async () => {
    const db = getDB();
    const [nodes, edges] = await Promise.all([db.nodes.toArray(), db.edges.toArray()]);
    const ideas = nodes.filter((n) => n.type === "idea" && !n.deleted_at && n.status !== "archived").length;
    return { matches: researchMatches(new Map(nodes.map((n) => [n.id, n])), edges), ideas };
  }, []);
}
