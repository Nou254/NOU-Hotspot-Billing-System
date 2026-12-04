/**
 * Public: password reset.
 * Route: /reset-password
 * Application: public
 *
 * Send a password reset code to the subscriber's phone.
 */

'use client';

import { useState } from 'react';
import Link from 'next/link';

import { apiFetch, ApiError } from '@nou/ui/src/lib/api';

export default function Page() {
  const [phone, setPhone] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);

  async function sendCode(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await apiFetch('/v1/public/auth/forgot-password', {
        method: 'POST',
        body: JSON.stringify({ phone: phone.replace(/\\s/g, '') }),
      });
      setSent(true);
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : 'We could not send a code. Please try again.',
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <main data-screen="P2-reset">
      <div className="auth" style={{ maxWidth: 420, margin: 'var(--space-5) auto' }}>
        <header className="auth__header">
          <p className="auth__kicker">N.O.U. Hotspot</p>
          <h1 className="auth__title">Reset your password</h1>
          <p className="auth__desc">
            Enter the mobile number on your account. We will send you a one-time
            code to set a new password.
          </p>
        </header>

        {error ? (
          <p className="auth__error" role="alert">
            {error}
          </p>
        ) : null}

        {sent ? (
          <div className="card" style={{ marginTop: 'var(--space-4)' }}>
            <p style={{ color: 'var(--color-text-secondary)' }}>
              We sent a code to <strong>{phone}</strong>. Enter it on the next
              screen to choose a new password.
            </p>
            <Link
              href={`/reset-password/verify?phone=${encodeURIComponent(phone)}`}
              className="btn btn--primary"
              style={{ marginTop: 'var(--space-4)', display: 'block' }}
            >
              Continue
            </Link>
          </div>
        ) : (
          <form className="auth__form" onSubmit={sendCode} noValidate>
            <div className="field">
              <label className="field__label" htmlFor="phone">
                Mobile number
              </label>
              <input
                className="field__input"
                id="phone"
                name="phone"
                type="tel"
                inputMode="tel"
                autoComplete="tel"
                placeholder="+254 7XX XXX XXX"
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
                required
              />
            </div>

            <button
              type="submit"
              className="button button--primary button--block"
              disabled={busy}
            >
              {busy ? 'Sending code…' : 'Send reset code'}
            </button>
          </form>
        )}

        <p className="auth__foot" style={{ marginTop: 'var(--space-5)' }}>
          Remember your password?{' '}
          <Link href="/login">Sign in</Link>
        </p>
      </div>
    </main>
  );
}

