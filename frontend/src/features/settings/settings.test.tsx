import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { Switch } from "../../components/Switch";
import { getConnection, setConnection } from "../../lib/connection";
import { Refused, SignedOut, Unreachable, apiFetch } from "../../lib/http";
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
