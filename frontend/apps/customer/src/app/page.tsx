'use client';

/** CP1 — Customer login
 *  Route: /
 *  Application: customer
 *  Specification: docs/chapters/18-the-customer-portal.md
 *
 *  The first step of the OTP sign-in: the subscriber enters their mobile
 *  number and the platform sends a one-time passcode. Unknown numbers are
 *  told to contact their ISP (the account is created by the ISP, not here).
 */

import { use, useState } from 'react';

export default function Page({ searchParams }: { searchParams: Promise<{ tenant?: string }> }) {
  const query = use(searchParams);
  const tenant = query.tenant ?? 'demo';

  const [phone, setPhone] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await fetch('/api/customer/auth/request-otp', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ phone }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setError(data.detail ?? 'We could not send a code to that number.');
        return;
      }

      window.location.href = `/auth/otp?phone=${encodeURIComponent(phone)}&tenant=${tenant}`;
    } catch {
      setError('We could not reach the service. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main data-screen="CP16">
      <div className="auth">
        <header className="auth__header">
          <p className="auth__kicker">N.O.U. Hotspot</p>
          <h1 className="auth__title">Sign in to your account</h1>
          <p className="auth__desc">
            Enter the mobile number your subscription is registered to. We will
            send you a one-time code.
          </p>
        </header>

        {error ? (
          <p className="auth__error" role="alert">
            {error}
          </p>
        ) : null}

        <form className="auth__form" onSubmit={submit} noValidate>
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
              pattern="^\+?254\d{9}$"
            />
          </div>

          <button type="submit" className="button button--primary button--block" disabled={submitting}>
            {submitting ? 'Sending code…' : 'Send code'}
          </button>
        </form>

        <p className="auth__meta">
          <a href="/auth/recovery">I cannot access my account</a>
        </p>

        <p className="auth__foot">
          Not a subscriber yet? Join your ISP&apos;s Wi-Fi and buy a plan from the
          hotspot page.
        </p>
      </div>
    </main>
  );
}
