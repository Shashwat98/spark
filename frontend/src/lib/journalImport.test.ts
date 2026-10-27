import { describe, expect, it } from "vitest";

import type { ConnectionState } from "./connection";
import { type ImportResult, importBlocker, importJournalFiles, importSummary } from "./journalImport";

const result = (outcome: ImportResult["outcome"], filename = "x.md"): ImportResult => ({ filename, outcome, dry_run: false });

describe("sending journal files", () => {
  it("sends each file raw, with its name and modified time, in name order", async () => {
    const calls: { url: string; body: unknown }[] = [];
    const fetchImpl = (async (url: string, init: RequestInit) => {
      calls.push({ url, body: init.body });
      const filename = new URL(url, "https://spark").searchParams.get("filename")!;
      return new Response(JSON.stringify(result("created", filename)), { status: 200 });
    }) as unknown as typeof fetch;
    const modified = Date.UTC(2024, 4, 2, 22, 30);
    const files = [
      new File(["Rain."], "2024-03-15.md", { lastModified: modified }),
      new File(["Sun."], "2024-03-14.md", { lastModified: modified }),
    ];
    const progress: number[] = [];

    const results = await importJournalFiles(files, (n) => progress.push(n), fetchImpl);

    expect(results.map((r) => r.filename)).toEqual(["2024-03-14.md", "2024-03-15.md"]);
    expect(progress).toEqual([1, 2]);
    const url = new URL(calls[0]!.url, "https://spark");
    expect(url.pathname).toBe("/api/ingest/journal-import");
    expect(url.searchParams.get("modified")).toBe("2024-05-02T22:30:00.000Z");
    expect(calls[0]!.body).toBe(files[1]);
  });
});

describe("the summary", () => {
  it("says what happened, briefly", () => {
    expect(importSummary([result("created"), result("created"), result("unchanged"), result("skipped")])).toBe(
      "Imported 2 entries · 1 already here · 1 skipped",
    );
    expect(importSummary([result("created"), result("updated")])).toBe("Imported 1 entry · 1 updated");
    expect(importSummary([result("updated"), result("updated")])).toBe("Updated 2 entries");
    expect(importSummary([result("unchanged")])).toBe("1 already here");
    expect(importSummary([])).toBe("Nothing to import");
  });
});

describe("when it can run", () => {
  const base = { laptopReachable: true, signedOut: false } as ConnectionState;
  it("needs the laptop and a signed-in device", () => {
    expect(importBlocker(base)).toBeNull();
    expect(importBlocker({ ...base, signedOut: true })).toBe("Sign in to import");
    expect(importBlocker({ ...base, laptopReachable: false })).not.toBeNull();
  });
});
