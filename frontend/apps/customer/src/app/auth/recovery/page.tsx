'use client';

/** CP1c — Account recovery
 *  Route: /auth/recovery
 *  Application: customer
 *  Specification: docs/chapters/18-the-customer-portal.md
 *
 *  Two steps: request a recovery code for the registered number, then verify
 *  it. When the subscriber cannot prove access to the number, the screen
 *  routes them to their ISP — the platform never resets an account it cannot
 *  verify.
 */

import { use, useState } from 'react';

export default function Page({ searchParams }: { searchParams: Promise<{ tenant?: string }> }) {
  const query = use(searchParams);
  const tenant = query.tenant ?? 'demo';

  const [step, setStep] = useState<'request' | 'verify'>('request');
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const request = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await fetch('/api/customer/auth/recovery', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ phone }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setError(data.detail ?? 'We could not start recovery for that number.');
        return;
      }

      setStep('verify');
    } catch {
      setError('We could not reach the service. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const verify = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await fetch('/api/customer/auth/recovery/verify', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ phone, code }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setError(data.detail ?? 'That code is not valid.');
        return;
      }

      window.location.href = `/dashboard?tenant=${tenant}`;
    } catch {
      setError('We could not verify the code. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main data-screen="CP1b">
      <div className="auth">
        <header className="auth__header">
          <p className="auth__kicker">Recovery</p>
          <h1 className="auth__title">
            {step === 'request' ? 'Recover your account' : 'Enter your code'}
          </h1>
          <p className="auth__desc">
            {step === 'request'
              ? 'Enter the mobile number your subscription is registered to.'
              : `We sent a recovery code to ${phone}.`}
          </p>
        </header>

        {error ? (
          <p className="auth__error" role="alert">
            {error}
          </p>
        ) : null}

        {step === 'request' ? (
          <form className="auth__form" onSubmit={request} noValidate>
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
              disabled={submitting}
            >
              {submitting ? 'Sending…' : 'Send recovery code'}
            </button>
          </form>
        ) : (
          <form className="auth__form" onSubmit={verify} noValidate>
            <div className="field">
              <label className="field__label" htmlFor="code">
                Recovery code
              </label>
              <input
                className="field__input"
                id="code"
                name="code"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                value={code}
                onChange={(event) => setCode(event.target.value)}
                required
              />
            </div>

            <button
              type="submit"
              className="button button--primary button--block"
              disabled={submitting || code.length < 6}
            >
              {submitting ? 'Verifying…' : 'Verify'}
            </button>
          </form>
        )}

        <p className="auth__meta">
          <a href="/">Back to sign in</a>
        </p>

        <p className="auth__foot">
          No access to your number? Contact your ISP — only they can verify your
          identity and restore the account.
        </p>
      </div>
    </main>
  );
}
