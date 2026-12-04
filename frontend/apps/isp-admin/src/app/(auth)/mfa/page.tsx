/**
 * P5 — MFA challenge
 * Route: /mfa
 * Application: isp-admin
 *
 * Completes a sign-in that requires a TOTP code. The credentials are submitted
 * together with the code through the shared auth client; the temporary password
 * is never stored.
 */

"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { ApiError, DEFAULT_TENANT_SLUG, loginStaff } from "@/lib/api";

export default function Page() {
  const router = useRouter();
  const [tenant, setTenant] = useState(DEFAULT_TENANT_SLUG);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await loginStaff({
        tenant,
        email,
        password,
        mfaCode: code,
      });
      router.replace("/dashboard");
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "The code could not be verified.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth-panel" data-screen="P5">
      <header className="auth-panel__head">
        <p className="auth-panel__eyebrow">Two-factor authentication</p>
        <h1 className="auth-panel__title">Enter your code</h1>
        <p className="auth-panel__lead">
          Open your authenticator app and enter the current six-digit code.
        </p>
      </header>

      <form className="auth-panel__form" onSubmit={onSubmit}>
          <label className="auth-field">
            <span>Workspace</span>
            <input
              name="tenant"
              value={tenant}
              onChange={(event) => setTenant(event.target.value)}
              autoComplete="organization"
              required
            />
          </label>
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

        <label className="auth-field">
          <span>One-time code</span>
          <input
            name="code"
            value={code}
            onChange={(event) => setCode(event.target.value.replace(/\D/g, "").slice(0, 8))}
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="[0-9]{6,8}"
            required
          />
        </label>

        {error ? <p className="auth-panel__error" role="alert">{error}</p> : null}

        <button className="btn btn--primary auth-panel__submit" type="submit" disabled={busy}>
          {busy ? "Verifying" : "Verify and sign in"}
        </button>
      </form>

      <p className="auth-panel__hint">
        Lost your authenticator? Ask another administrator to reset MFA for your
        account.
      </p>
    </section>
  );
}
