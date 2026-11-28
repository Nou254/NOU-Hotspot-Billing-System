// superadmin API access. The client itself is shared: one implementation of
// auth, session storage and error handling for every app.
export {
  API_BASE_URL,
  ApiError,
  DEFAULT_TENANT_SLUG,
  apiFetch,
  clearSession,
  getSession,
  getToken,
  loginNouStaff,
  loginStaff,
  logout,
  saveSession,
} from "@nou/ui/src/lib/api";
export type { Session, SessionRole } from "@nou/ui/src/lib/api";
