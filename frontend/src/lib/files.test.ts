import "fake-indexeddb/auto";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { getConnection, setConnection } from "./connection";
import { SparkDB, type SyncRow } from "./db";
import { type Upload, fileFacts, httpUpload, pdfPageCount, sha256Hex, uploadFiles, waitingFiles } from "./files";
import { Refused, SignedOut, Unreachable } from "./http";
import { create } from "./repo";
import { SyncEngine, type Transport } from "./sync";

let db: SparkDB;
let n = 0;

beforeEach(async () => {
  db = new SparkDB(`files-${++n}`);
  await db.open();
  setConnection({ laptopReachable: null, pending: 0, syncing: false, aiJobs: 0, problem: null });
});

afterEach(async () => {
  db.close();
  await db.delete();
});

const blob = (text = "%PDF-1.7 sails") => new Blob([text], { type: "application/pdf" });

/** An attachment row with its file waiting, as the capture sheet leaves them. */
async function captured(): Promise<SyncRow> {
  const file = blob();
  const row = await create(
    "attachments",
    { node_id: "n1", filename: "a.pdf", mime_type: "application/pdf", size_bytes: file.size, sha256: "x", storage_path: null },
    db,
  );
  await db.files.put({ id: row.id, blob: file, name: "a.pdf", added_at: row.created_at });
  return row;
}

/** The laptop accepted the row: it leaves the outbox. */
const synced = () => db.outbox.clear();

function recording(outcome: Awaited<ReturnType<Upload>> | Error = "done"): Upload & { calls: string[] } {
  const calls: string[] = [];
  const upload = async (id: string) => {
    calls.push(id);
    if (outcome instanceof Error) throw outcome;
    return outcome;
  };
  return Object.assign(upload, { calls });
}

describe("reading a file on the device", () => {
  it("hashes with sha256", async () => {
    expect(await sha256Hex(new Blob(["abc"]))).toBe("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
  });

  it("counts pages when the PDF says so plainly, else gives null", async () => {
    expect(await pdfPageCount(new Blob(["%PDF-1.5\n1 0 obj <</Linearized 1/L 9/N 412/T 3>> endobj"]))).toBe(412);
    expect(await pdfPageCount(new Blob(["<</Type /Pages /Count 2>> <</Type /Page>> <</Type/Page /X 1>>"]))).toBe(2);
    expect(await pdfPageCount(new Blob(["%PDF-1.7 compressed object streams"]))).toBeNull();
  });

  it("describes a file by pages and size", () => {
    expect(fileFacts(2.4 * 1024 * 1024, 12)).toBe("12 pages · 2.4 MB");
    expect(fileFacts(300 * 1024, 1)).toBe("1 page · 300 KB");
    expect(fileFacts(5 * 1024 * 1024, null)).toBe("5.0 MB");
  });
});

describe("uploads (P2-09)", () => {
  it("a file waits until its row has reached the laptop, then uploads and is let go", async () => {
    const row = await captured();
    const upload = recording();

    expect(await uploadFiles(db, upload)).toBe(0); // the row is still in the outbox
    await synced();
    expect(await uploadFiles(db, upload)).toBe(1);

    expect(upload.calls).toEqual([row.id]);
    expect(await db.files.count()).toBe(0);
  });

  it("'later' (no DATA_DIR on the laptop yet) keeps it for the next sync", async () => {
    await captured();
    await synced();

    expect(await uploadFiles(db, recording("later"))).toBe(0);
    expect(await waitingFiles(db)).toBe(1);
  });

  it("a refused file needs a look and isn't sent again", async () => {
    const row = await captured();
    await synced();
    const upload = recording(new Refused(422, "The file doesn't match its attachment."));

    await uploadFiles(db, upload);
    await uploadFiles(db, upload);

    expect(upload.calls).toHaveLength(1);
    expect(await waitingFiles(db)).toBe(0);
    expect(await db.rejected.toArray()).toMatchObject([
      { table: "attachments", row_id: row.id, reason: "The file doesn't match its attachment." },
    ]);
  });

  it("an undone attachment, or one the laptop already has, drops its file unsent", async () => {
    const undone = await captured();
    const arrived = await captured();
    await synced();
    await db.attachments.update(undone.id, { deleted_at: "2026-10-23T10:00:00Z" });
    await db.attachments.update(arrived.id, { storage_path: "attachments/x.pdf" });
    const upload = recording();

    await uploadFiles(db, upload);

    expect(upload.calls).toEqual([]);
    expect(await db.files.count()).toBe(0);
  });

  it("network trouble propagates, so sync reports the laptop as unreachable", async () => {
    await captured();
    await synced();

    await expect(uploadFiles(db, recording(new Unreachable("down")))).rejects.toBeInstanceOf(Unreachable);
    expect(await waitingFiles(db)).toBe(1);
  });

  it.each([
    [200, "done"],
    [503, "later"],
    [404, "later"],
  ] as const)("HTTP %i is %s", async (status, outcome) => {
    const fetchImpl = async () => new Response(status === 200 ? "{}" : null, { status });
    expect(await httpUpload(fetchImpl)("id", blob())).toBe(outcome);
  });

  it("HTTP 422 is Refused with the laptop's words; 401 is SignedOut; no answer is Unreachable", async () => {
    const refused = async () => new Response(JSON.stringify({ detail: "Too big." }), { status: 422 });
    await expect(httpUpload(refused)("id", blob())).rejects.toMatchObject({ status: 422, message: "Too big." });
    await expect(httpUpload(async () => new Response(null, { status: 401 }))("id", blob())).rejects.toBeInstanceOf(SignedOut);
    const down = async (): Promise<Response> => {
      throw new TypeError("Failed to fetch");
    };
    await expect(httpUpload(down)("id", blob())).rejects.toBeInstanceOf(Unreachable);
  });

  it("the sync engine uploads after push and pull", async () => {
    const row = await captured();
    const upload = recording();
    const transport: Transport = {
      push: async (changes) => ({ accepted: changes.map((c) => c.row.id), rejected: [] }),
      pull: async (cursor) => ({ changes: [], cursor, has_more: false }),
      upload,
    };
    const engine = new SyncEngine({ db, transport, intervalMs: 60_000 });

    await engine.syncNow();
    engine.stop();

    expect(upload.calls).toEqual([row.id]);
    expect(await db.files.count()).toBe(0);
    expect(getConnection().laptopReachable).toBe(true);
  });
});
