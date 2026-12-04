/**
 * Captive portal device identity.
 *
 * The access controller writes a MAC cookie after the device is authorised.
 * The portal reads it to associate a checkout with the device. Values are
 * validated before use so a malformed cookie cannot be sent to the API.
 */

const MAC_COOKIE = "nou_mac";
const MAC_PATTERN = /^[0-9a-f]{2}(?::[0-9a-f]{2}){5}$/i;

export function normalizeMac(value: string | null | undefined): string | null {
  if (!value) return null;
  const candidate = value.trim().replaceAll("-", ":").toLowerCase();
  return MAC_PATTERN.test(candidate) ? candidate : null;
}

export function readMacCookie(): string | null {
  if (typeof document === "undefined") return null;
  const cookies = document.cookie.split(";");
  for (const entry of cookies) {
    const [name, ...rest] = entry.trim().split("=");
    if (name === MAC_COOKIE) {
      return normalizeMac(decodeURIComponent(rest.join("=")));
    }
  }
  return null;
}

export function macFromQuery(): string | null {
  if (typeof window === "undefined") return null;
  return normalizeMac(new URLSearchParams(window.location.search).get("mac"));
}

export function resolveDeviceMac(): string | null {
  return readMacCookie() ?? macFromQuery();
}

export function clearMacCookie(): void {
  document.cookie = `${MAC_COOKIE}=; Path=/; Max-Age=0; SameSite=Lax`;
}
