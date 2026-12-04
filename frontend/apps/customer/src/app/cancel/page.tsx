'use client';

/** CP11 — Cancellation
 *  Route: /cancel
 *  Application: customer
 *  Specification: docs/chapters/18-the-customer-portal.md
 *
 *  Two steps: confirm the consequences, then record a reason. The
 *  subscription stays active until the period ends; CP11a confirms the
 *  request was recorded.
 */

import { use, useState } from 'react';

type Step = 'confirm' | 'reason' | 'done';

export default function Page({ searchParams }: { searchParams: Promise<{ tenant?: string }> }) {
  const query = use(searchParams);
  const tenant = query.tenant ?? 'demo';

  const [step, setStep] = useState<Step>('confirm');
  const [reason, setReason] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await fetch('/api/customer/subscription/cancellation', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ reason }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setError(data.detail ?? 'We could not record the cancellation.');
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
      <main data-screen="CP10">
        <div className="cp">
          <div className="cp__state cp__state--confirmed" role="status">
            <span aria-hidden="true">✓</span>
            <div>
              <strong>Cancellation recorded</strong>
              <p>
                Your subscription will end at the close of the current period.
                You keep full access until then, and you can renew any time
                before it ends.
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
    <main data-screen="CP10">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">Subscription</p>
          <h1 className="cp__title">
            {step === 'confirm' ? 'Cancel your subscription' : 'Tell us why'}
          </h1>
        </header>

        {error ? (
          <p className="cp__error" role="alert">
            {error}
          </p>
        ) : null}

        {step === 'confirm' ? (
          <>
            <section className="cp__panel">
              <div className="cp__section">
                <h2>What happens next</h2>
                <p className="cp__desc">
                  Your subscription stays active until the end of the period you
                  have already paid for. After that it will not renew, and your
                  devices will be disconnected.
                </p>
                <p className="cp__desc">
                  You can renew at any time before the period ends to keep your
                  connection.
                </p>
              </div>

              <div className="cp__actions">
                <button
                  type="button"
                  className="cp__submit"
                  onClick={() => setStep('reason')}
                >
                  Continue
                </button>
                <a className="button button--secondary" href="/dashboard">
                  Keep my subscription
                </a>
              </div>
            </section>
          </>
        ) : (
          <form className="cp__panel cp__form" onSubmit={submit} noValidate>
            <div className="cp__field">
              <label htmlFor="reason">Why are you cancelling?</label>
              <select
                id="reason"
                name="reason"
                value={reason}
                onChange={(event) => setReason(event.target.value)}
                required
              >
                <option value="">Select a reason</option>
                <option value="too-expensive">It costs too much</option>
                <option value="too-slow">The connection is too slow</option>
                <option value="unreliable">The connection is unreliable</option>
                <option value="moved">I moved somewhere else</option>
                <option value="elsewhere">I found another provider</option>
                <option value="other">Other</option>
              </select>
            </div>

            <button type="submit" className="cp__submit" disabled={submitting || !reason}>
              {submitting ? 'Recording…' : 'Cancel my subscription'}
            </button>
          </form>
        )}

        <div className="cp__actions">
          <a className="cp__link" href="/subscription">
            Back to subscription
          </a>
        </div>
      </div>
    </main>
  );
}
