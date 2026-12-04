/**
 * Browser API client for the N.O.U. Hotspot Biller backend.
 *
 * The base URL is build-time configuration: ``NEXT_PUBLIC_API_URL`` in each
 * app's ``.env.local``. The token is kept in ``localStorage`` and sent as a
 * bearer token; the API also sets an httpOnly session cookie, so both browser
 * and direct API calls work.
 *
 * Every failure is an :class:`ApiError` carrying the problem+json detail, so a
 * screen can render the server's message instead of a generic banner.
 */

const DEFAULT_BASE_URL = "http://localhost:8001";
const DEFAULT_TENANT = "safarinet";

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? DEFAULT_BASE_URL;
export const DEFAULT_TENANT_SLUG =
  process.env.NEXT_PUBLIC_DEFAULT_TENANT ?? DEFAULT_TENANT;

const SESSION_KEY = "nou.session";

export type SessionRole =
  | "isp_owner"
  | "isp_admin"
  | "isp_staff"
  | "isp_readonly"
  | "nou_support"
  | "nou_billing"
  | "nou_admin"
  | "nou_superadmin"
  | (string & {});

export type Session = {
  access_token: string;
  token_type: string;
  expires_at: string;
  role: SessionRole;
  tenant?: string;
};

export class ApiError extends Error {
  readonly status: number;
  readonly code: string | undefined;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function readJson(text: string): Record<string, unknown> | null {
  if (!text) return null;
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function getSession(): Session | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(SESSION_KEY);
  if (!raw) return null;
  const parsed = readJson(raw);
  if (!parsed || typeof parsed.access_token !== "string") return null;
  return parsed as unknown as Session;
}

export function getToken(): string | null {
  return getSession()?.access_token ?? null;
}

export function saveSession(session: Session): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(SESSION_KEY, JSON.stringify(session));
}

export function clearSession(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(SESSION_KEY);
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiError(
      `Cannot reach the API at ${API_BASE_URL}. Is the backend running?`,
      0,
    );
  }

  const text = await response.text();
  const data = readJson(text);

  if (!response.ok) {
    const detail =
      (data?.detail as string | undefined) ??
      (data?.title as string | undefined) ??
      `Request failed with status ${response.status}.`;
    throw new ApiError(
      detail,
      response.status,
      data?.error_code as string | undefined,
    );
  }

  return data as T;
}

export async function loginStaff(input: {
  tenant?: string;
  email: string;
  password: string;
  mfaCode?: string;
}): Promise<Session> {
  const tenant = input.tenant?.trim().toLowerCase() || DEFAULT_TENANT_SLUG;
  const session = await apiFetch<Session>(
    `/v1/auth/login?tenant=${encodeURIComponent(tenant)}`,
    {
      method: "POST",
      body: JSON.stringify({
        email: input.email,
        password: input.password,
        mfa_code: input.mfaCode || null,
      }),
    },
  );
  saveSession(session);
  return session;
}

export async function loginNouStaff(input: {
  email: string;
  password: string;
  mfaCode?: string;
}): Promise<Session> {
  const session = await apiFetch<Session>("/v1/auth/nou/login", {
    method: "POST",
    body: JSON.stringify({
      email: input.email,
      password: input.password,
      mfa_code: input.mfaCode || null,
    }),
  });
  saveSession(session);
  return session;
}

export async function logout(): Promise<void> {
  try {
    await apiFetch<Record<string, unknown>>("/v1/auth/logout", {
      method: "POST",
    });
  } finally {
    clearSession();
  }
}
