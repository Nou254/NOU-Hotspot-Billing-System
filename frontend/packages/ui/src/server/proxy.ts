/**
 * Server-side proxy from each app's `/api/*` route handlers to the FastAPI
 * backend at `/v1/*`.
 *
 * The browsers talk to their own origin (`/api/...`), which keeps cookies
 * first-party and avoids a CORS preflight for every screen. This module does
 * the path translation and forwards the credential headers untouched.
 */

import type { NextRequest } from "next/server";

const BACKEND_URL = (
  process.env.API_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://127.0.0.1:8001"
).replace(/\/+$/, "");

/**
 * Front-end paths that differ from the backend's route names. The pattern is
 * matched against the path with the leading `/api/` removed.
 */
const REWRITES: ReadonlyArray<readonly [RegExp, string]> = [
  [/^customer\/auth\/request-otp$/, "auth/customer/otp/request"],
  [/^customer\/auth\/verify-otp$/, "auth/customer/otp/verify"],
  // Account recovery is the same OTP exchange: a code to the registered number.
  [/^customer\/auth\/recovery$/, "auth/customer/otp/request"],
  [/^customer\/auth\/recovery\/verify$/, "auth/customer/otp/verify"],
  [/^customer\/subscription\/cancellation$/, "customer/subscription/cancel"],
  [/^vouchers\/redeem$/, "captive/voucher/redeem"],
  [/^checkout$/, "captive/payment/initiate"],
  [/^payments\/([^/]+)$/, "public/payments/$1"],
  [/^isp\/onboarding$/, "public/signup"],
  [/^users\/?$/, "isp/staff"],
  [/^users\/([^/]+)$/, "isp/staff/$1"],
];

function backendPath(pathname: string): string {
  let rest = pathname.replace(/^\/api\/?/, "");
  for (const [pattern, target] of REWRITES) {
    if (pattern.test(rest)) {
      rest = rest.replace(pattern, target);
      break;
    }
  }
  return `/v1/${rest}`;
}

const STRIPPED_REQUEST_HEADERS = [
  "host",
  "connection",
  "content-length",
  "accept-encoding",
];

const STRIPPED_RESPONSE_HEADERS = ["content-encoding", "content-length"];

export async function proxyToBackend(request: NextRequest): Promise<Response> {
  const incoming = new URL(request.url);
  const target = new URL(`${BACKEND_URL}${backendPath(incoming.pathname)}`);
  target.search = incoming.search;

  const headers = new Headers(request.headers);
  for (const name of STRIPPED_REQUEST_HEADERS) headers.delete(name);

  // Pages may carry the tenant as a query parameter; the API reads the header.
  if (!headers.has("x-tenant-slug")) {
    const tenant = incoming.searchParams.get("tenant");
    if (tenant) headers.set("x-tenant-slug", tenant);
  }

  const method = request.method.toUpperCase();
  const hasBody = method !== "GET" && method !== "HEAD";
  const body = hasBody ? await request.arrayBuffer() : null;

  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method,
      headers,
      body,
      redirect: "manual",
      cache: "no-store",
    });
  } catch {
    return Response.json(
      {
        type: "about:blank",
        title: "Service Unavailable",
        status: 503,
        detail: `The API at ${BACKEND_URL} is not reachable.`,
      },
      { status: 503 },
    );
  }

  const responseHeaders = new Headers(upstream.headers);
  for (const name of STRIPPED_RESPONSE_HEADERS) responseHeaders.delete(name);
  return new Response(await upstream.arrayBuffer(), {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders,
  });
}

export const proxyMethods = [
  "GET",
  "POST",
  "PUT",
  "PATCH",
  "DELETE",
  "HEAD",
  "OPTIONS",
] as const;
