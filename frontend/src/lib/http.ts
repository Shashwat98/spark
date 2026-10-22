/**
 * Calls to the laptop's API (same origin; the session cookie rides along). Two failures
 * matter to the app: the laptop didn't answer, or it says this device isn't signed in.
 */

/** The laptop didn't answer (offline, laptop off, Tailscale down) or failed. */
export class Unreachable extends Error {}
/** The laptop answered 401: this device needs to sign in. */
export class SignedOut extends Error {}
/** The laptop refused the request (4xx other than 401), with its message. */
export class Refused extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function apiFetch(
  url: string,
  init: RequestInit = {},
  fetchImpl: typeof fetch = (...args) => fetch(...args),
): Promise<Response> {
  let response: Response;
  try {
    response = await fetchImpl(url, { credentials: "same-origin", cache: "no-store", ...init });
  } catch (error) {
    throw new Unreachable(String(error));
  }
  if (response.status === 401) throw new SignedOut();
  if (response.status >= 400 && response.status < 500) {
    const body = (await response.json().catch(() => ({}))) as { detail?: unknown };
    throw new Refused(response.status, typeof body.detail === "string" ? body.detail : "The laptop refused that.");
  }
  if (!response.ok) throw new Unreachable(`HTTP ${response.status}`);
  return response;
}

export async function apiJson<T>(url: string, init: RequestInit = {}, fetchImpl?: typeof fetch): Promise<T> {
  const response = await apiFetch(url, init, fetchImpl);
  return (await response.json()) as T;
}

export function jsonBody(body: unknown, method = "POST"): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}
