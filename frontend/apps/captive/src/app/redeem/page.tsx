'use client';

/** C7 — Voucher redemption
 *  Route: /portal/redeem
 *  Application: captive
 *  Specification: docs/chapters/17-the-captive-portal.md
 *
 *  Valid codes create or extend a subscription and hand control to C6.
 *  Invalid or already-used codes stay on the page with an inline message and
 *  the code still in the field.
 */

import { use, useState } from 'react';

export default function Page({
  searchParams,
}: {
  searchParams: Promise<{ tenant?: string }>;
}) {
  const query = use(searchParams);
  const tenant = query.tenant ?? 'demo';

  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await fetch('/portal/api/vouchers/redeem', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ code: code.trim() }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setError(data.detail ?? 'That voucher code is not valid.');
        return;
      }

      const data = (await res.json()) as { subscription_id: string };
      window.location.href = `/portal/connected/${data.subscription_id}?tenant=${tenant}`;
    } catch {
      setError('We could not redeem the voucher. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main data-screen="C7">
      <div className="c7">
        <header className="c7__header">
          <div>
            <p className="c7__kicker">Voucher</p>
            <h1 className="c7__title">Redeem a voucher</h1>
          </div>
          <a className="c7__back" href="/portal">
            <svg viewBox="0 0 24 24" className="c7__back-icon" aria-hidden="true">
              <polyline
                points="15 18 9 12 15 6"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <span>Back</span>
          </a>
        </header>

        <p className="c7__intro">
          Enter the voucher code printed on your card or sent to you by your
          ISP.
        </p>

        {error ? (
          <p className="c7__error" role="alert">
            {error}
          </p>
        ) : null}

        <form className="c7__form" onSubmit={submit} noValidate>
          <div className="c7__field">
            <label htmlFor="code">Voucher code</label>
            <input
              id="code"
              name="code"
              type="text"
              className="c7__input"
              value={code}
              placeholder="e.g. 3FD9-2K7L"
              autoComplete="off"
              autoCapitalize="characters"
              maxLength={20}
              onChange={(event) => setCode(event.target.value)}
              required
            />
          </div>

          <button type="submit" className="c7__submit" disabled={submitting || code.trim().length === 0}>
            {submitting ? 'Redeeming…' : 'Redeem'}
          </button>
        </form>

        <p className="c7__foot">
          <a href="/portal">Back to start</a>
        </p>
      </div>
    </main>
  );
}
