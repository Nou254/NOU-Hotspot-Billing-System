"use client";

/**
 * P4 - Staff login (superadmin).
 * Route: /login
 * Application: superadmin
 *
 * N.O.U. staff are global: the endpoint is ``/v1/auth/nou/login`` and no
 * workspace is required.
 */

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { ApiError, loginNouStaff } from "@/lib/api";

export default function Page() {
  const router = useRouter();
  const [email, setEmail] = useState("admin@nouhb.ke");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await loginNouStaff({ email, password });
      router.replace("/dashboard");
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Unable to sign in.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth-panel" data-screen="P4">
      <header className="auth-panel__head">
        <p className="auth-panel__eyebrow">N.O.U. Hotspot Biller</p>
        <h1 className="auth-panel__title">Platform sign in</h1>
        <p className="auth-panel__lead">
          N.O.U. staff access to tenants and billing.
        </p>
      </header>

      <form className="auth-panel__form" onSubmit={onSubmit}>
        <label className="auth-field">
          <span>Email</span>
          <input
            name="email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="username"
            required
          />
        </label>

        <label className="auth-field">
          <span>Password</span>
          <input
            name="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            minLength={8}
            required
          />
        </label>

        {error ? (
          <p className="auth-panel__error" role="alert">
            {error}
          </p>
        ) : null}

        <button
          className="btn btn--primary auth-panel__submit"
          type="submit"
          disabled={busy}
        >
          {busy ? "Signing in" : "Sign in"}
        </button>
      </form>

      <p className="auth-panel__hint">
        Demo platform admin admin@nouhb.ke, password Demo1234!
      </p>
    </section>
  );
}
