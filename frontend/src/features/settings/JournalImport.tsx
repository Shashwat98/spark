/**
 * "Import journal files" in Settings → Journal (P2-18, D-084): pick text or Markdown
 * files, and each becomes a private journal entry on the laptop, dated from its name, its
 * first line or when it was saved. Imported again, an entry is updated, never doubled.
 * The entries arrive in the Journal with the sync that follows.
 */

import { useMutation } from "@tanstack/react-query";
import { useRef, useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { Refused } from "../../lib/http";
import { JOURNAL_FILES, importBlocker, importJournalFiles, importSummary } from "../../lib/journalImport";
import { getSyncEngine } from "../../lib/sync";

export function JournalImport() {
  const connection = useConnection();
  const picker = useRef<HTMLInputElement>(null);
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
  const run = useMutation({
    mutationFn: (files: File[]) => {
      setProgress({ done: 0, total: files.length });
      return importJournalFiles(files, (done) => setProgress({ done, total: files.length }));
    },
    onSuccess: (results) => {
      if (results.some((r) => r.outcome === "created" || r.outcome === "updated")) void getSyncEngine().syncNow();
    },
    onSettled: () => setProgress(null),
  });
  const blocker = importBlocker(connection);
  const skipped = run.data?.filter((r) => r.outcome === "skipped") ?? [];

  return (
    <div>
      <span className="flex flex-wrap items-center gap-3">
        <Button disabled={Boolean(blocker) || run.isPending} onClick={() => picker.current?.click()}>
          {progress ? `Importing ${progress.done} of ${progress.total}…` : "Import journal files"}
        </Button>
        {blocker && <span className="type-caption">{blocker}</span>}
      </span>
      <input
        ref={picker}
        type="file"
        multiple
        accept={JOURNAL_FILES}
        hidden
        aria-label="Journal files to import"
        onChange={(event) => {
          const files = [...(event.target.files ?? [])];
          event.target.value = ""; // the same files can be picked again
          if (files.length) run.mutate(files);
        }}
      />
      <p className="type-caption mt-3">
        Text or Markdown, one entry a file, dated by its name (2024-03-14), its first line or when it was saved.
        Imported entries are private.
      </p>
      {run.data && !blocker && (
        <p role="status" className="type-body-s mt-2">
          {importSummary(run.data)}
        </p>
      )}
      {skipped.length > 0 && !blocker && (
        <ul aria-label="Skipped files" className="type-caption mt-1 break-words">
          {skipped.map((r) => (
            <li key={r.filename}>
              {r.filename}: {r.reason}
            </li>
          ))}
        </ul>
      )}
      {run.isError && (
        <p role="status" className="type-body-s mt-2 break-words text-attention">
          {run.error instanceof Refused ? run.error.message : "The import stopped part way. Try again; nothing is doubled."}
        </p>
      )}
    </div>
  );
}
