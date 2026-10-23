/**
 * Sign in (P1-13): one token field. Not separately designed; composed from the design
 * system and flagged for review (D-037, D-051). Signing in only lets this device sync:
 * capture keeps working without it (CLAUDE.md non-negotiables).
 */

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { type FormEvent, useState } from "react";

import { useConnection } from "../../app/devState";
import { Button } from "../../components/Button";
import { TextField } from "../../components/Input";
import { Panel } from "../../components/Panel";
import { ScreenHeader } from "../../components/ScreenHeader";
import { laptopUnavailableReason } from "../../lib/connection";
import { SignedOut, Unreachable, apiFetch, jsonBody } from "../../lib/http";
import { SESSION_QUERY, checkSession } from "../../lib/session";
import { getSyncEngine } from "../../lib/sync";
import { showToast } from "../../lib/toast";

export function LoginPage() {
  const [token, setToken] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const queries = useQueryClient();
  const offline = laptopUnavailableReason(useConnection()); // "Needs the laptop" when unreachable
  const session = useQuery({ queryKey: SESSION_QUERY, queryFn: checkSession, retry: false });

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      await apiFetch("/api/auth/login", jsonBody({ token: token.trim() }));
      setToken("");
      await queries.invalidateQueries({ queryKey: SESSION_QUERY });
      void getSyncEngine().syncNow();
      showToast("Signed in");
      await navigate({ to: "/" });
    } catch (error) {
      setMessage(
        error instanceof SignedOut
          ? "That token doesn’t match. Check SPARK_API_TOKEN in the laptop’s .env."
          : error instanceof Unreachable
            ? "The laptop didn’t answer. Try again when it’s on."
            : "That didn’t work. Try again.",
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <ScreenHeader title="Sign in" back={{ to: "/settings", label: "Settings" }} />
      {session.data === true ? (
        <Panel>
          <p className="type-body">This device is signed in and syncs with the laptop.</p>
        </Panel>
      ) : (
        <form onSubmit={submit} className="max-w-[420px]">
          <p className="type-body-s text-ink-muted">
            Use the token from <code className="font-ui">SPARK_API_TOKEN</code> in the laptop’s
            .env. This device then stays signed in for about a year. Logging works without it;
            signing in lets it sync.
          </p>
          <TextField
            label="Token"
            type="password"
            name="token"
            autoComplete="current-password"
            value={token}
            onChange={(event) => setToken(event.target.value)}
            className="mt-6"
            data-autofocus
          />
          {message && (
            <p role="alert" className="type-body-s mt-3">
              {message}
            </p>
          )}
          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Button variant="primary" type="submit" disabled={!token.trim() || busy || Boolean(offline)}>
              {busy ? "Signing in…" : "Sign in"}
            </Button>
            {offline && <span className="type-caption">{offline}</span>}
          </div>
        </form>
      )}
    </>
  );
}
