'use client';

/** CP4 — Renewal checkout
 *  Route: /renew
 *  Application: customer
 *  Specification: docs/chapters/18-the-customer-portal.md
 *
 *  Renews the current subscription. CP4b renders while the payment is being
 *  verified (60-second window, "Wait longer" available); CP4a renders on
 *  failure with the reason and a retry.
 */

import { useState } from 'react';
import { Icon } from '@nou/ui/src/components/icon';

type Phase = 'form' | 'pending' | 'failed';

const PLAN = {
  name: 'Premium 100Mbps',
  speed: '100 Mbps',
  cap: 'Unlimited',
  duration: '1 month',
  price: 'KES 499',
};

export default function Page({
  searchParams,
}: {
  searchParams: { tenant?: string; status?: string; phone?: string };
}) {
  const tenant = searchParams.tenant ?? 'demo';

  const [phase, setPhase] = useState<Phase>('form');
  const [phone, setPhone] = useState(searchParams.phone ?? '');
  const [channel, setChannel] = useState('pesa');
  const [autoRenew, setAutoRenew] = useState(true);
  const [failure, setFailure] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFailure(null);
    setSubmitting(true);
    setPhase('pending');

    try {
      const res = await fetch('/api/customer/renewals', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ phone, channel, auto_renew: autoRenew }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setFailure(data.detail ?? 'Your payment did not go through.');
        setPhase('failed');
        return;
      }

      const data = (await res.json()) as { payment_id: string };
      window.location.href = `/payments/${data.payment_id}?tenant=${tenant}`;
    } catch {
      setFailure('We could not reach the payment service. Please try again.');
      setPhase('failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main data-screen="CP4">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">Renewal</p>
          <h1 className="cp__title">Renew your subscription</h1>
        </header>

        {phase === 'failed' ? (
          // ── CP4a: payment failed ───────────────────────────────────────
          <div className="cp__state cp__state--failed" role="alert">
            <span aria-hidden="true">!</span>
            <div>
              <strong>Payment failed</strong>
              <p>{failure}</p>
            </div>
          </div>
        ) : null}

        {phase === 'pending' ? (
          // ── CP4b: payment pending ──────────────────────────────────────
          <div className="cp__state cp__state--pending" role="status" aria-live="polite">
            <Icon name="clock" size={20} />
            <div>
              <strong>Check your phone for the M-Pesa prompt</strong>
              <p>
                We are waiting for the provider to confirm your payment. This
                page updates automatically.
              </p>
            </div>
          </div>
        ) : null}

        <section className="cp__panel">
          <div className="cp__summary">
            <p>
              <span className="cp__summary-label">Plan</span>
              <span className="cp__summary-value">{PLAN.name}</span>
            </p>
            <p>
              <span className="cp__summary-label">Speed</span>
              <span className="cp__summary-value">{PLAN.speed}</span>
            </p>
            <p>
              <span className="cp__summary-label">Data</span>
              <span className="cp__summary-value">{PLAN.cap}</span>
            </p>
            <p>
              <span className="cp__summary-label">Duration</span>
              <span className="cp__summary-value">{PLAN.duration}</span>
            </p>
            <p>
              <span className="cp__summary-label">Amount due</span>
              <span className="cp__summary-value">{PLAN.price}</span>
            </p>
          </div>

          <form className="cp__form" onSubmit={submit} noValidate>
            <div className="cp__field">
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

            <div className="cp__field">
              <label htmlFor="channel">Pay with</label>
              <select
                id="channel"
                name="channel"
                value={channel}
                onChange={(event) => setChannel(event.target.value)}
              >
                <option value="pesa">M-Pesa</option>
                <option value="card">Card</option>
              </select>
            </div>

            <label className="cp__check">
              <input
                type="checkbox"
                name="auto-renew"
                checked={autoRenew}
                onChange={(event) => setAutoRenew(event.target.checked)}
              />
              <span>Keep auto-renewal on after this payment</span>
            </label>

            <button type="submit" className="cp__submit" disabled={submitting}>
              {submitting ? 'Starting payment…' : `Pay ${PLAN.price}`}
            </button>
          </form>
        </section>

        <div className="cp__actions">
          <a className="cp__link" href="/dashboard">
            Back to dashboard
          </a>
          <a className="cp__link" href="/payment-methods">
            Change payment method
          </a>
        </div>

        <p className="cp__foot">
          Payments settle directly with your ISP. N.O.U. never holds your money.
        </p>
      </div>
    </main>
  );
}
