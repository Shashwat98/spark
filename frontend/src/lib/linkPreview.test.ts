import { describe, expect, it } from "vitest";

import { type LinkPreview, previewLines } from "./linkPreview";

const PAPER: LinkPreview = {
  url: "https://arxiv.org/abs/1706.03762",
  kind: "paper",
  found: true,
  title: "Attention Is All You Need",
  site: "arXiv",
  year: 2017,
  authors: ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar", "Jakob Uszkoreit"],
  pdf: true,
};

describe("the link preview card (SCREENS §3.3–3.4)", () => {
  it("offline, or before the laptop answers: the shared title (or the address) and the domain", () => {
    expect(previewLines(null, "https://www.example.org/a")).toEqual({
      title: "https://www.example.org/a",
      caption: "example.org",
      authors: null,
    });
    expect(previewLines("Shared title", "https://example.org/a").title).toBe("Shared title");
  });

  it("a paper shows title, source, year and the first authors", () => {
    expect(previewLines(null, PAPER.url, PAPER)).toEqual({
      title: "Attention Is All You Need",
      caption: "arXiv · 2017",
      authors: "Ashish Vaswani, Noam Shazeer, Niki Parmar et al.",
    });
  });

  it("a title you were given wins over the page's own", () => {
    expect(previewLines("My reading", PAPER.url, PAPER).title).toBe("My reading");
  });

  it("a page shows its site name and year, without authors", () => {
    const page: LinkPreview = { ...PAPER, kind: "web", site: "Space Notes", year: 2024, title: "Ion drives" };
    expect(previewLines(null, "https://space.example/ion", page)).toEqual({
      title: "Ion drives",
      caption: "Space Notes · 2024",
      authors: null,
    });
  });

  it("nothing found keeps the plain card", () => {
    const empty: LinkPreview = { url: PAPER.url, kind: "web", found: false, title: null, site: "x", year: null, authors: [], pdf: false };
    expect(previewLines(null, "https://example.org/a", empty)).toEqual({
      title: "https://example.org/a",
      caption: "example.org",
      authors: null,
    });
  });
});
