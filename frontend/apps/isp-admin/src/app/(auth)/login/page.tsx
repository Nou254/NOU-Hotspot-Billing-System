"use client";

/**
 * P4 - Staff login (ISP admin).
 * Route: /login
 * Application: isp-admin
 *
 * The workspace is sent as ``?tenant=`` because every frontend runs on
 * localhost during local verification (Chapter 22 §22.5.1).
 */

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { ApiError, DEFAULT_TENANT_SLUG, loginStaff } from "@/lib/api";

export default function Page() {
  const router = useRouter();
  const [tenant, setTenant] = useState(DEFAULT_TENANT_SLUG);
  const [email, setEmail] = useState("admin@safarinet.co.ke");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await loginStaff({ tenant, email, password });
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
        <h1 className="auth-panel__title">ISP admin sign in</h1>
        <p className="auth-panel__lead">
          Sign in with your workspace and staff account.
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
            autoCapitalize="none"
            spellCheck={false}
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
        Demo workspace safarinet, owner admin@safarinet.co.ke, password
        Demo1234!
      </p>
    </section>
  );
}
