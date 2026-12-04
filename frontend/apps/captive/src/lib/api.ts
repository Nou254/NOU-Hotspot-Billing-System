/**
 * Captive portal API access.
 *
 * The portal runs before a subscriber has a session, so calls carry the tenant
 * slug and the device MAC instead of a bearer token. The shared client is used
 * for errors and JSON handling.
 */

import { apiFetch, DEFAULT_TENANT_SLUG, ApiError } from "@nou/ui/src/lib/api";

export { ApiError };

export function tenantSlug(): string {
  if (typeof window === "undefined") return DEFAULT_TENANT_SLUG;
  return (
    new URLSearchParams(window.location.search).get("tenant") ??
    process.env.NEXT_PUBLIC_DEFAULT_TENANT ??
    DEFAULT_TENANT_SLUG
  );
}

export type PortalPackage = {
  id: string;
  version_id: string;
  code: string;
  name: string;
  price_minor: number;
  speed_down_kbps: number;
  duration_hours: number;
  data_cap_mb: number | null;
};

export async function listPackages(): Promise<PortalPackage[]> {
  const payload = await apiFetch<{ items: PortalPackage[] }>(
    `/v1/public/packages?tenant=${encodeURIComponent(tenantSlug())}`,
  );
  return payload.items;
}

export async function selectPackage(
  packageVersionId: string,
  msisdn: string,
): Promise<{ payment_id: string; authorization_url?: string }> {
  return apiFetch<{ payment_id: string; authorization_url?: string }>(
    `/v1/public/checkout?tenant=${encodeURIComponent(tenantSlug())}`,
    {
      method: "POST",
      body: JSON.stringify({
        package_version_id: packageVersionId,
        msisdn,
        mac: readMac(),
      }),
    },
  );
}

export function readMac(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)(?:nou_mac|mac)=([^;]+)/);
  return match ? decodeURIComponent(match[1] ?? "") : null;
}
