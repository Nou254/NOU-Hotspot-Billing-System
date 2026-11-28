'use client';

/** I2 — ISP onboarding
 *  Route: /onboarding
 *  Application: isp-admin
 *  Specification: docs/chapters/19-isp-administration.md
 *
 *  Two steps: the tenant's billing identity, then its first payment channel.
 *  I2a shows once onboarding is complete.
 */

import { useState } from 'react';

type Step = 1 | 2 | 'done';

export default function Page() {
  const [step, setStep] = useState<Step>(1);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [channel, setChannel] = useState('pesa-mock');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const finish = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await fetch('/api/isp/onboarding', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ name, email, phone, payment_channel: channel }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setError(data.detail ?? 'We could not complete onboarding.');
        return;
      }

      setStep('done');
    } catch {
      setError('We could not reach the service. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  if (step === 'done') {
    return (
      <main data-screen="I2a">
        <div className="app-shell__content">
          <div className="breadcrumb">
            <a href="/dashboard">Dashboard</a>
            <span className="breadcrumb__sep">/</span>
            <span>Onboarding</span>
          </div>

          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">
              ✓
            </span>
            <p className="empty-state__title">Onboarding complete</p>
            <p className="empty-state__detail">
              Your tenant is ready. Enroll a router, publish a package, and
              subscribers can buy from the captive portal.
            </p>
            <a className="empty-state__action btn btn--primary" href="/dashboard">
              Go to dashboard
            </a>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main data-screen="I2">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Onboarding</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Setup</p>
          <h1 className="app-shell__title">Finish setting up your ISP</h1>
          <p className="app-shell__desc">
            Two steps left before you can sell packages and enroll routers.
          </p>
        </header>

        <div className="card">
          <ul className="setup-list">
            <li className={`setup-list__item${step >= 1 ? ' setup-list__item--done' : ''}`}>
              <span className="setup-list__check" aria-hidden="true">
                {step >= 1 ? '✓' : ''}
              </span>
              <span className="setup-list__text">
                <span className="setup-list__label">Account details</span>
                <span className="setup-list__hint">
                  Trading name and contact for platform billing.
                </span>
              </span>
            </li>
            <li className={`setup-list__item${step === 2 ? ' setup-list__item--done' : ''}`}>
              <span className="setup-list__check" aria-hidden="true">
                {step === 2 ? '✓' : ''}
              </span>
              <span className="setup-list__text">
                <span className="setup-list__label">Payment channel</span>
                <span className="setup-list__hint">Where subscribers pay you.</span>
              </span>
            </li>
          </ul>
        </div>

        {error ? (
          <p className="form-error" role="alert">
            {error}
          </p>
        ) : null}

        {step === 1 ? (
          <form
            className="card app-form"
            onSubmit={(event) => {
              event.preventDefault();
              if (!name.trim() || !email.trim()) {
                setError('Trading name and contact email are required.');
                return;
              }
              setError(null);
              setStep(2);
            }}
          >
            <h2 className="card__title">Account details</h2>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="name">
                Trading name
              </label>
              <input
                className="app-form__field"
                id="name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="SafariNet ISP"
                required
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="email">
                Billing email
              </label>
              <input
                className="app-form__field"
                id="email"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="billing@safarinet.co.ke"
                required
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="phone">
                Billing phone
              </label>
              <input
                className="app-form__field"
                id="phone"
                type="tel"
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
                placeholder="+254 7XX XXX XXX"
              />
            </div>

            <div className="app-form__actions">
              <button type="submit" className="btn btn--primary">
                Continue
              </button>
            </div>
          </form>
        ) : (
          <form className="card app-form" onSubmit={finish}>
            <h2 className="card__title">Payment channel</h2>
            <p className="card__desc">
              Subscriber payments settle directly to this channel. N.O.U. never
              holds subscriber money.
            </p>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="channel">
                Channel
              </label>
              <select
                className="app-form__field"
                id="channel"
                value={channel}
                onChange={(event) => setChannel(event.target.value)}
              >
                <option value="pesa-mock">M-Pesa (mock) — no credentials needed</option>
                <option value="pesa">M-Pesa via Daraja</option>
                <option value="aggregator">Card via aggregator</option>
              </select>
            </div>

            <p className="app-form__hint">
              The mock channel simulates the provider callback so the whole money
              loop can be verified locally.
            </p>

            <div className="app-form__actions">
              <button
                type="button"
                className="btn btn--ghost"
                onClick={() => setStep(1)}
              >
                Back
              </button>
              <button type="submit" className="btn btn--primary" disabled={submitting}>
                {submitting ? 'Saving…' : 'Finish onboarding'}
              </button>
            </div>
          </form>
        )}
      </div>
    </main>
  );
}
