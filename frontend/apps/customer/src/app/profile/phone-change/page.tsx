'use client';

/** CP8b — Phone change
 *  Route: /profile/phone-change
 *  Application: customer
 *  Specification: docs/chapters/18-the-customer-portal.md §18.8.2
 *
 *  The change is applied only after both numbers are proved: an OTP to the
 *  new number (the CP8c state) and an OTP to the current number. Losing one
 *  of the two sends the subscriber to the ISP's recovery path instead.
 */

import { use, useState } from 'react';

type Step = 'new-phone' | 'new-otp' | 'current-otp' | 'done';

export default function Page({ searchParams }: { searchParams: Promise<{ tenant?: string }> }) {
  const query = use(searchParams);
  const tenant = query.tenant ?? 'demo';

  const [step, setStep] = useState<Step>('new-phone');
  const [newPhone, setNewPhone] = useState('');
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const request = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await fetch('/api/customer/profile/phone-change/request', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ new_phone: newPhone }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setError(data.detail ?? 'We could not send a code to that number.');
        return;
      }

      setCode('');
      setStep('new-otp');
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
      const res = await fetch('/api/customer/profile/phone-change/verify', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({
          new_phone: newPhone,
          code,
          stage: step === 'new-otp' ? 'new' : 'current',
        }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setError(data.detail ?? 'That code is not valid.');
        return;
      }

      setCode('');
      setStep(step === 'new-otp' ? 'current-otp' : 'done');
    } catch {
      setError('We could not verify the code. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  if (step === 'done') {
    return (
      <main data-screen="CP8a">
        <div className="cp">
          <div className="cp__state cp__state--confirmed" role="status">
            <span aria-hidden="true">✓</span>
            <div>
              <strong>Your mobile number has been changed</strong>
              <p>
                Future codes and receipts will be sent to {newPhone}. Use the new
                number the next time you sign in.
              </p>
            </div>
          </div>
          <div className="cp__actions">
            <a className="button button--primary" href="/dashboard">
              Back to dashboard
            </a>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main data-screen="CP8a">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">Account</p>
          <h1 className="cp__title">Change mobile number</h1>
          <p className="cp__desc">
            {step === 'new-phone'
              ? 'We verify the new number first, then the number on your account.'
              : step === 'new-otp'
                ? `Enter the code we sent to ${newPhone}.`
                : 'Enter the code we sent to your current number.'}
          </p>
        </header>

        {error ? (
          <p className="cp__error" role="alert">
            {error}
          </p>
        ) : null}

        {step === 'new-phone' ? (
          <form className="cp__panel cp__form" onSubmit={request} noValidate>
            <div className="cp__field">
              <label htmlFor="new-phone">New mobile number</label>
              <input
                id="new-phone"
                name="new-phone"
                type="tel"
                inputMode="tel"
                autoComplete="tel"
                placeholder="+254 7XX XXX XXX"
                value={newPhone}
                onChange={(event) => setNewPhone(event.target.value)}
                required
                pattern="^\+?254\d{9}$"
              />
            </div>

            <button type="submit" className="cp__submit" disabled={submitting}>
              {submitting ? 'Sending…' : 'Send code to new number'}
            </button>
          </form>
        ) : (
          <form className="cp__panel cp__form" onSubmit={verify} noValidate>
            <div className="cp__field">
              <label htmlFor="code">
                {step === 'new-otp' ? 'Code sent to the new number' : 'Code sent to your current number'}
              </label>
              <input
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

            <button type="submit" className="cp__submit" disabled={submitting || code.length < 6}>
              {submitting ? 'Verifying…' : 'Verify'}
            </button>
          </form>
        )}

        <div className="cp__actions">
          <a className="cp__link" href="/profile">
            Cancel and go back
          </a>
        </div>

        <p className="cp__foot">
          Do not have access to both numbers? Contact your ISP to verify your
          identity manually.
        </p>
      </div>
    </main>
  );
}
