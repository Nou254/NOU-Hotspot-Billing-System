/**
 * Catch-all API proxy for the captive portal.
 *
 * Every screen calls `/api/...` on its own origin; this forwards to the
 * backend's `/v1/...` with cookies and tenant headers intact.
 */

import type { NextRequest } from "next/server";

import { proxyToBackend } from "@nou/ui/src/server/proxy";

export const dynamic = "force-dynamic";

export const GET = (request: NextRequest) => proxyToBackend(request);
export const POST = (request: NextRequest) => proxyToBackend(request);
export const PUT = (request: NextRequest) => proxyToBackend(request);
export const PATCH = (request: NextRequest) => proxyToBackend(request);
export const DELETE = (request: NextRequest) => proxyToBackend(request);
