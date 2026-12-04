/**
 * S5 — Impersonation
 * Route: /tenants/:id/impersonate
 * Application: superadmin
 *
 * Opens a short-lived, audited support session for one tenant. The token is
 * kept in memory only and expires automatically.
 */

"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ApiError, apiFetch, saveSession } from "@/lib/api";

type Impersonation = { access_token: string; expires_at: string; tenant?: string; role?: string };

export default function Page() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const start = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const session = await apiFetch<Impersonation>(`/v1/superadmin/tenants/${params.id}/impersonate`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      });
      saveSession({
        access_token: session.access_token,
        token_type: "bearer",
        expires_at: session.expires_at,
        role: session.role ?? "isp_owner",
        tenant: session.tenant,
      });
      router.push("/dashboard");
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Could not start the support session.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main data-screen="S5">
      <div className="app-shell__content">
        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Support</p>
          <h1 className="app-shell__title">Impersonate tenant</h1>
          <p className="app-shell__desc">
            This opens an audited support session. The reason is recorded against
            the tenant and the session expires automatically.
          </p>
        </header>

        <form className="card app-form" onSubmit={start}>
          <h2 className="card__title">Support session</h2>
          <div className="app-form__group">
            <label className="app-form__label" htmlFor="reason">Reason</label>
            <textarea
              id="reason"
              className="app-form__field"
              required
              minLength={4}
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              placeholder="Investigating the payment callback reported by the tenant"
            />
          </div>
          {error ? <p className="form-error" role="alert">{error}</p> : null}
          <div className="app-form__actions">
            <a className="btn btn--ghost" href="/tenants">Cancel</a>
            <button className="btn btn--primary" type="submit" disabled={busy}>
              {busy ? "Opening…" : "Start support session"}
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}
