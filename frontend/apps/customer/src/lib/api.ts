/**
 * Customer portal API access.
 *
 * The implementation lives in @nou/ui so every app shares session storage,
 * error handling and the base URL. This module adds customer-only helpers.
 */

export {
  API_BASE_URL,
  ApiError,
  DEFAULT_TENANT_SLUG,
  apiFetch,
  clearSession,
  getSession,
  getToken,
  loginStaff,
  logout,
  saveSession,
} from "@nou/ui/src/lib/api";
export type { Session, SessionRole } from "@nou/ui/src/lib/api";

import { apiFetch } from "@nou/ui/src/lib/api";

export type CustomerProfile = {
  subscriber_id: string;
  msisdn: string;
  name: string | null;
  email: string | null;
  status: string;
};

export async function getProfile(): Promise<CustomerProfile> {
  return apiFetch<CustomerProfile>("/v1/customer/profile");
}

export async function requestPhoneChange(msisdn: string): Promise<{ requested: boolean }> {
  return apiFetch<{ requested: boolean }>("/v1/customer/profile/phone-change/request", {
    method: "POST",
    body: JSON.stringify({ msisdn }),
  });
}

export async function verifyPhoneChange(code: string): Promise<{ changed: boolean }> {
  return apiFetch<{ changed: boolean }>("/v1/customer/profile/phone-change/verify", {
    method: "POST",
    body: JSON.stringify({ code }),
  });
}
