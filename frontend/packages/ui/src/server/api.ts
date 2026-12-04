/**
 * Server-component API access.
 *
 * Pages run on the server, so they cannot read the browser's localStorage
 * token. They forward the request's cookies instead: the API sets an httpOnly
 * `nou_session` cookie on login, which is the credential a server render needs.
 *
 * A failed call returns `null` rather than throwing, so a page can render its
 * empty state instead of a 500 (for example when a visitor is not signed in).
 */

import { cookies, headers } from "next/headers";

export const SERVER_API_URL = (
  process.env.API_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://127.0.0.1:8001"
).replace(/\/+$/, "");

export type ServerApiOptions = {
  tenant?: string;
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
};

export async function serverApi<T>(
  path: string,
  options: ServerApiOptions = {},
): Promise<T | null> {
  const cookieStore = await cookies();
  const headerStore = await headers();
  const tenant =
    options.tenant ??
    headerStore.get("x-tenant-slug") ??
    process.env.NEXT_PUBLIC_DEFAULT_TENANT ??
    "safarinet";

  const requestHeaders = new Headers({
    accept: "application/json",
    "x-tenant-slug": tenant,
  });
  const cookieHeader = cookieStore
    .getAll()
    .map((cookie) => `${cookie.name}=${cookie.value}`)
    .join("; ");
  if (cookieHeader) requestHeaders.set("cookie", cookieHeader);
  if (options.body !== undefined) {
    requestHeaders.set("content-type", "application/json");
  }

  const url = `${SERVER_API_URL}/v1/${path.replace(/^\/+/, "")}`;
  try {
    const response = await fetch(url, {
      method: options.method ?? "GET",
      headers: requestHeaders,
      body: options.body === undefined ? null : JSON.stringify(options.body),
      cache: "no-store",
    });
    if (!response.ok) return null;
    return (await response.json()) as T;
  } catch {
    return null;
  }
}

/** ISO timestamp → ``2026-10-05 14:22 (EAT)``, the format the screens use. */
export function formatNairobi(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Africa/Nairobi",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(date);
  const get = (type: string) => parts.find((part) => part.type === type)?.value ?? "";
  return `${get("year")}-${get("month")}-${get("day")} ${get("hour")}:${get("minute")} (EAT)`;
}

/** Minor units → ``KSh 1,200``. */
export function formatKes(minor: number | null | undefined): string {
  if (minor === null || minor === undefined) return "—";
  const whole = minor / 100;
  return `KSh ${whole.toLocaleString("en-KE", {
    minimumFractionDigits: whole % 1 === 0 ? 0 : 2,
    maximumFractionDigits: 2,
  })}`;
}
