/** Is this device signed in to the laptop? (P1-13) */

import { SignedOut, apiFetch } from "./http";

export const SESSION_QUERY = ["session"] as const;

/** true if this device has a working session; false if not; throws if the laptop is away. */
export async function checkSession(): Promise<boolean> {
  try {
    await apiFetch("/api/auth/session");
    return true;
  } catch (error) {
    if (error instanceof SignedOut) return false;
    throw error;
  }
}
