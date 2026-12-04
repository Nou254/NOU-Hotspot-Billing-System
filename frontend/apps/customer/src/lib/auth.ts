/**
 * Customer authentication helpers.
 *
 * Subscribers sign in with a phone number and a one-time code. The session is
 * stored by the shared client so portal and API calls use the same credential.
 */

import { apiFetch, saveSession, type Session } from "@nou/ui/src/lib/api";

export async function requestCustomerCode(msisdn: string): Promise<{ sent: boolean }> {
  return apiFetch<{ sent: boolean }>("/v1/auth/customer/request-code", {
    method: "POST",
    body: JSON.stringify({ msisdn }),
  });
}

export async function verifyCustomerCode(
  msisdn: string,
  code: string,
): Promise<Session> {
  const session = await apiFetch<Session>("/v1/auth/customer/verify", {
    method: "POST",
    body: JSON.stringify({ msisdn, code }),
  });
  saveSession(session);
  return session;
}
