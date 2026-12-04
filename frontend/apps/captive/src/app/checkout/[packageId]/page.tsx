'use client';

/** C3 — Checkout
 *  Route: /portal/checkout/:packageId
 *  Application: captive
 *  Specification: docs/chapters/17-the-captive-portal.md
 *
 *  Collects the subscriber's phone, proxies the payment to the tenant's
 *  configured channel and hands control to C4. Re-renders with the C5 state
 *  (same route, form still filled in, retry) when payment initiation fails.
 */

import { use, useState } from 'react';

const CHANNELS = [
  { id: 'pesa', name: 'M-Pesa', description: 'M-Pesa STK Push' },
  { id: 'card', name: 'Card', description: 'Visa / Mastercard' },
];

const DEFAULT_CHANNEL = CHANNELS[0]?.id ?? 'pesa';

export default function Page({
  params,
  searchParams,
}: {
  params: Promise<{ packageId: string }>;
  searchParams: Promise<{ tenant?: string; phone?: string; renew?: string }>;
}) {
  const routeParams = use(params);
  const query = use(searchParams);
  const tenant = query.tenant ?? 'demo';
  const packageId = routeParams.packageId;

  const [phone, setPhone] = useState(query.phone ?? '');
  const [channel, setChannel] = useState(DEFAULT_CHANNEL);
  const [autoRenew, setAutoRenew] = useState(query.renew === 'on');
  const [failure, setFailure] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFailure(null);
    setSubmitting(true);

    try {
      const res = await fetch('/portal/api/checkout', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({
          package_id: packageId,
          phone,
          channel,
          auto_renew: autoRenew,
        }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setFailure(data.detail ?? 'We could not start the payment. Please try again.');
        return;
      }

      const data = (await res.json()) as { transaction_id: string };
      window.location.href = `/portal/pay/${data.transaction_id}?tenant=${tenant}`;
    } catch {
      setFailure('We could not reach the payment service. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  if (failure) {
    return (
      <main data-screen="C3">
        <div className="c5">
          <span className="c5__icon" aria-hidden="true">
            !
          </span>
          <p className="c5__lead">Payment failed</p>
          <p className="c5__reason">{failure}</p>
          <form method="post" className="c5__form" onSubmit={submit}>
            <button type="submit" className="c5__retry" disabled={submitting}>
              {submitting ? 'Retrying…' : 'Try again'}
            </button>
          </form>
          <a className="c5__reason" href={`/portal/checkout/${packageId}`}>
            Change payment method
          </a>
        </div>
      </main>
    );
  }

  return (
    <main data-screen="C3">
      <div className="c3">
        <header className="c3__header">
          <div>
            <p className="c3__kicker">Checkout</p>
            <h1 className="c3__title">Confirm and pay</h1>
          </div>
          <a className="c3__back" href="/portal/plans">
            <svg viewBox="0 0 24 24" className="c3__back-icon" aria-hidden="true">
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

        <form className="c3__form" onSubmit={submit} noValidate>
          <div className="c3__field">
            <label htmlFor="phone">Mobile number</label>
            <input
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

          <div className="c3__field">
            <label htmlFor="channel">Pay with</label>
            <select
              id="channel"
              name="channel"
              value={channel}
              onChange={(event) => setChannel(event.target.value)}
            >
              {CHANNELS.map((option) => (
                <option key={option.id} value={option.id}>
                  {option.name} — {option.description}
                </option>
              ))}
            </select>
          </div>

          <label className="c3__check">
            <input
              type="checkbox"
              name="renew"
              checked={autoRenew}
              onChange={(event) => setAutoRenew(event.target.checked)}
            />
            <span>Auto-renew this subscription</span>
          </label>

          <button type="submit" className="c3__submit" disabled={submitting}>
            {submitting ? 'Starting payment…' : 'Pay now'}
          </button>
        </form>

        <p className="c3__note">
          You will receive a prompt on your phone. Enter your PIN to complete the
          payment.
        </p>

        <p className="c3__foot">
          <a href="mailto:support@nouhb.ke">Need help? Contact support</a>
        </p>
      </div>
    </main>
  );
}
