import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { Switch } from "../../components/Switch";
import { type ConnectionState, getConnection, setConnection } from "../../lib/connection";
import { type ExportResult, backupProblem, exportBlocker, lastExportLine } from "../../lib/export";
import { Refused, SignedOut, Unreachable, apiFetch } from "../../lib/http";
import { weekMinutesFrom } from "../../lib/settings";
import { clockOrDate, timeAgo } from "../../lib/time";

describe("status-row time phrases", () => {
  const now = new Date("2026-10-22T18:40:00Z");
  it.each([
    ["2026-10-22T18:39:50Z", "just now"],
    ["2026-10-22T18:38:00Z", "2 min ago"],
    ["2026-10-22T15:40:00Z", "3 h ago"],
    ["2026-10-20T09:00:00Z", "20 Oct"],
  ])("%s → %s", (iso, phrase) => {
    expect(timeAgo(iso, now)).toBe(phrase);
  });

  it("shows a clock time today and a date otherwise", () => {
    expect(clockOrDate("2026-10-21T08:00:00Z", now)).toBe("21 Oct");
    expect(clockOrDate(now.toISOString(), now)).toMatch(/^\d{2}:\d{2}$/);
  });
});

describe("hours a week for all goals", () => {
  it.each([
    ["8", 480],
    [" 7.5 ", 450],
    ["7,5", 450],
    ["0", 0],
    ["168", 10080],
    ["", null],
    ["169", null],
    ["-1", null],
    ["lots", null],
  ])("%j → %j minutes", (text, minutes) => {
    expect(weekMinutesFrom(text)).toBe(minutes);
  });
});

describe("offline since", () => {
  it("is set when the laptop stops answering and cleared when it answers", () => {
    setConnection({ laptopReachable: true });
    expect(getConnection().offlineSince).toBeNull();

    setConnection({ laptopReachable: false });
    const since = getConnection().offlineSince;
    expect(since).toBeTruthy();

    setConnection({ laptopReachable: false, pending: 2 });
    expect(getConnection().offlineSince).toBe(since); // still the first moment it went quiet

    setConnection({ laptopReachable: true });
    expect(getConnection().offlineSince).toBeNull();
  });
});

describe("talking to the laptop", () => {
  const respond = (response: Response | Error) =>
    (async () => {
      if (response instanceof Error) throw response;
      return response;
    }) as unknown as typeof fetch;

  it.each([
    [new TypeError("Failed to fetch"), Unreachable],
    [new Response("", { status: 401 }), SignedOut],
    [Response.json({ detail: "That token doesn't match" }, { status: 422 }), Refused],
    [new Response("", { status: 503 }), Unreachable],
  ])("maps failures (%#)", async (response, kind) => {
    await expect(apiFetch("/api/x", {}, respond(response))).rejects.toBeInstanceOf(kind);
  });

  it("keeps the laptop's message on a refusal", async () => {
    const refusal = apiFetch("/api/x", {}, respond(Response.json({ detail: "Name is too long" }, { status: 422 })));
    await expect(refusal).rejects.toThrow("Name is too long");
  });
});

describe("switch", () => {
  it("is a labelled switch with its state", () => {
    const html = renderToStaticMarkup(<Switch label="Music" checked onChange={() => {}} />);
    expect(html).toContain('role="switch"');
    expect(html).toContain('aria-checked="true"');
    expect(html).toMatch(/aria-labelledby="([^"]+)"[\s\S]*id="\1"[^>]*>Music</);
  });
});

describe("export everything (P1-18)", () => {
  const online: ConnectionState = { laptopReachable: true, pending: 0, syncing: false, aiJobs: 0, problem: null };
  const last: ExportResult = {
    exported_at: "2026-10-23T03:00:00Z",
    trigger: "nightly",
    folder: "/home/me/spark-export",
    counts: { areas: 1, trackers: 1, metrics: 2, metric_logs: 9, quick_logs: 0, tasks: 3, task_completions: 1, nodes: 4, attachments: 0 },
    dump_file: "db/spark-2026-10-23-0300.dump",
    dump_bytes: 52_000,
    dump_error: null,
  };

  it("runs only when the laptop can", () => {
    const status = { folder: last.folder, last };
    expect(exportBlocker(online, status)).toBeNull();
    expect(exportBlocker({ ...online, laptopReachable: false }, status)).toBe("Needs the laptop");
    expect(exportBlocker({ ...online, signedOut: true }, status)).toBe("Sign in to export");
    expect(exportBlocker(online, { folder: null, last: null })).toBe("Set EXPORT_DIR in the laptop’s .env first");
  });

  it("says when and where the last export went", () => {
    const now = new Date("2026-10-23T03:02:00Z");
    expect(lastExportLine(last, now)).toBe("Last export 2 min ago, overnight, to /home/me/spark-export");
    expect(lastExportLine({ ...last, trigger: "manual" }, now)).toBe(
      "Last export 2 min ago, to /home/me/spark-export",
    );
  });

  it("names a backup that didn't run, and nothing otherwise", () => {
    expect(backupProblem(last)).toBeNull();
    expect(backupProblem({ ...last, dump_file: null, dump_bytes: null, dump_error: "Docker isn’t running." })).toBe(
      "The database backup didn’t run: Docker isn’t running.",
    );
  });
});
