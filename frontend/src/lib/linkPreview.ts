/**
 * The capture sheet's link preview (SCREENS.md §3.3–3.4, P2-07, D-073): title, source and
 * year, read by the laptop while it's reachable. Offline, or before the answer arrives,
 * the sheet shows the shared title (or the address) and the domain, as in Phase 1. Saving
 * never waits for it; ingestion fills the saved link in later either way.
 */

import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import type { components } from "./api-types";
import { apiJson } from "./http";

export type LinkPreview = components["schemas"]["LinkPreviewOut"];

export const PREVIEW_DEBOUNCE_MS = 500;

export function fetchLinkPreview(url: string): Promise<LinkPreview> {
  return apiJson<LinkPreview>(`/api/links/preview?url=${encodeURIComponent(url)}`);
}

export interface PreviewLines {
  title: string;
  /** "arXiv · 2017", "Space Notes · 2024", or the domain. */
  caption: string;
  /** "Ashish Vaswani, Noam Shazeer, Niki Parmar et al.", papers only. */
  authors: string | null;
}

const hostOf = (url: string) => new URL(url).hostname.replace(/^www\./, "");

/** What the preview card says: a title you gave wins over the page's own. */
export function previewLines(sharedTitle: string | null, url: string, preview?: LinkPreview): PreviewLines {
  const found = preview?.found ? preview : undefined;
  const site = found?.site ?? hostOf(url);
  const authors = found && found.kind === "paper" && found.authors.length > 0
    ? found.authors.slice(0, 3).join(", ") + (found.authors.length > 3 ? " et al." : "")
    : null;
  return {
    title: sharedTitle || found?.title || url,
    caption: found?.year ? `${site} · ${found.year}` : site,
    authors,
  };
}

function useDebounced<T>(value: T, ms: number): T {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), ms);
    return () => clearTimeout(timer);
  }, [value, ms]);
  return settled;
}

/** The laptop's preview of a link, once typing settles; undefined until then or offline. */
export function useLinkPreview(url: string | null, enabled: boolean): LinkPreview | undefined {
  const settled = useDebounced(url, PREVIEW_DEBOUNCE_MS);
  const query = useQuery({
    queryKey: ["link-preview", settled],
    queryFn: () => fetchLinkPreview(settled!),
    enabled: enabled && Boolean(settled) && settled === url,
    staleTime: 60 * 60 * 1000,
    retry: false,
  });
  return settled === url ? query.data : undefined;
}
