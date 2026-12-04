'use client';

/** CP1b — OTP verification
 *  Route: /auth/otp
 *  Application: customer
 *  Specification: docs/chapters/18-the-customer-portal.md
 *
 *  Six single-digit fields. A correct code sets the session and continues to
 *  the dashboard; a wrong code stays here with the attempts remaining. Three
 *  wrong attempts or an expired code force a new code.
 */

import { use, useRef, useState } from 'react';

const CODE_LENGTH = 6;

export default function Page({
  searchParams,
}: {
  searchParams: Promise<{ phone?: string; tenant?: string }>;
}) {
  const query = use(searchParams);
  const phone = query.phone ?? '';
  const tenant = query.tenant ?? 'demo';

  const [digits, setDigits] = useState<string[]>(Array(CODE_LENGTH).fill(''));
  const [error, setError] = useState<string | null>(null);
  const [attempts, setAttempts] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);
  const inputs = useRef<Array<HTMLInputElement | null>>([]);

  const code = digits.join('');

  const setDigit = (index: number, value: string) => {
    const digit = value.replace(/\D/g, '').slice(-1);
    setDigits((current) => {
      const next = [...current];
      next[index] = digit;
      return next;
    });
    if (digit && index < CODE_LENGTH - 1) {
      inputs.current[index + 1]?.focus();
    }
  };

  const onKeyDown = (index: number, event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Backspace' && !digits[index] && index > 0) {
      inputs.current[index - 1]?.focus();
    }
  };

  const verify = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await fetch('/api/customer/auth/verify-otp', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ phone, code }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string; attempts_remaining?: number };
        setError(
          data.detail ??
            `That code did not work. ${data.attempts_remaining ?? 0} attempts remaining.`,
        );
        setAttempts((current) => current + 1);
        setDigits(Array(CODE_LENGTH).fill(''));
        inputs.current[0]?.focus();
        return;
      }

      window.location.href = `/dashboard?tenant=${tenant}`;
    } catch {
      setError('We could not verify the code. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const resend = async () => {
    setResending(true);
    setError(null);
    try {
      await fetch('/api/customer/auth/request-otp', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ phone }),
      });
      setDigits(Array(CODE_LENGTH).fill(''));
      setAttempts(0);
      inputs.current[0]?.focus();
    } finally {
      setResending(false);
    }
  };

  return (
    <main data-screen="CP1">
      <div className="auth">
        <header className="auth__header">
          <p className="auth__kicker">Sign in</p>
          <h1 className="auth__title">Enter your code</h1>
          <p className="auth__desc">
            We sent a six-digit code to {phone || 'your mobile number'}. It
            expires in five minutes.
          </p>
        </header>

        {error ? (
          <p className="auth__error" role="alert">
            {error}
          </p>
        ) : null}

        <form className="cp__form cp__form--otp" onSubmit={verify} noValidate>
          <div className="cp__otp" role="group" aria-label="One-time passcode">
            {digits.map((digit, index) => (
              <input
                key={index}
                ref={(element) => {
                  inputs.current[index] = element;
                }}
                inputMode="numeric"
                autoComplete={index === 0 ? 'one-time-code' : 'off'}
                aria-label={`Digit ${index + 1} of ${CODE_LENGTH}`}
                maxLength={1}
                value={digit}
                onChange={(event) => setDigit(index, event.target.value)}
                onKeyDown={(event) => onKeyDown(index, event)}
              />
            ))}
          </div>

          <div className="cp__otp-actions">
            <button
              type="submit"
              className="cp__submit"
              disabled={submitting || code.length !== CODE_LENGTH}
            >
              {submitting ? 'Verifying…' : 'Verify'}
            </button>
            <button
              type="button"
              className="cp__ghost"
              onClick={() => void resend()}
              disabled={resending}
            >
              {resending ? 'Sending…' : 'Send a new code'}
            </button>
          </div>
        </form>

        <p className="cp__link">
          <a href="/auth/recovery">I cannot access my account</a>
        </p>

        {attempts >= 3 ? (
          <p className="auth__error" role="alert">
            Too many incorrect attempts. Request a new code to continue.
          </p>
        ) : null}
      </div>
    </main>
  );
}
