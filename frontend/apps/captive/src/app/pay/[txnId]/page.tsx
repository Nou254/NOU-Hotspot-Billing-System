'use client';

/** C4 — Payment pending
 *  Route: /portal/pay/:txnId
 *  Application: captive
 *  Specification: docs/chapters/17-the-captive-portal.md
 *
 *  Polls the payment status. Shows the masked phone and the "check your
 *  phone" message. After 3 minutes without a definitive status it offers
 *  "Wait" (continues polling) and "Cancel" (returns to C3).
 */

import { use, useCallback, useEffect, useState } from 'react';
import { Icon } from '@nou/ui/src/components/icon';

const POLL_INTERVAL_MS = 4000;
const TIMEOUT_MS = 3 * 60 * 1000;

type Status = 'pending' | 'verification_pending' | 'verified' | 'failed' | 'timed_out';

export default function Page({
  params,
  searchParams,
}: {
  params: Promise<{ txnId: string }>;
  searchParams: Promise<{ tenant?: string; subscriptionId?: string; phone?: string }>;
}) {
  const routeParams = use(params);
  const query = use(searchParams);
  const tenant = query.tenant ?? 'demo';
  const txnId = routeParams.txnId;

  const [status, setStatus] = useState<Status>('pending');
  const [maskedPhone, setMaskedPhone] = useState(query.phone ?? '•••• ••• 678');
  const [provider, setProvider] = useState('M-Pesa');
  const [waited, setWaited] = useState(false);
  const [timedOut, setTimedOut] = useState(false);

  useEffect(() => {
    let cancelled = false;

    const poll = async () => {
      try {
        const res = await fetch(`/portal/api/payments/${txnId}?tenant=${tenant}`, {
          cache: 'no-store',
        });
        if (!res.ok) return;

        const data = (await res.json()) as {
          status: Status;
          subscriber?: { phone_masked?: string };
          channel?: { name?: string };
          subscription_id?: string;
        };
        if (cancelled) return;

        setStatus(data.status);
        if (data.subscriber?.phone_masked) setMaskedPhone(data.subscriber.phone_masked);
        if (data.channel?.name) setProvider(data.channel.name);

        if (data.status === 'verified') {
          const subscriptionId = data.subscription_id ?? query.subscriptionId ?? txnId;
          window.location.href = `/portal/connected/${subscriptionId}?tenant=${tenant}`;
        }
        if (data.status === 'failed') {
          window.location.href = `/portal/checkout/new?tenant=${tenant}`;
        }
      } catch {
        // Transient failure while the captive network is still walled off.
      }
    };

    void poll();
    const interval = window.setInterval(() => void poll(), POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
  }, [tenant, txnId, query.subscriptionId]);

  useEffect(() => {
    const timer = window.setTimeout(() => setTimedOut(true), TIMEOUT_MS);
    return () => window.clearTimeout(timer);
  }, []);

  const cancel = useCallback(() => {
    window.location.href = `/portal/checkout/new?tenant=${tenant}`;
  }, [tenant]);

  if (timedOut && !waited) {
    return (
      <main data-screen="C4">
        <div className="c4">
          <span className="c4__icon" aria-hidden="true">
            <Icon name="clock" />
          </span>
          <p className="c4__lead">This is taking longer than expected</p>
          <p className="c4__detail">
            We have not received confirmation from {provider} yet. You can keep
            waiting or start again.
          </p>
          <div className="c4__options">
            <button className="c4__continue" onClick={() => setWaited(true)}>
              Keep waiting
            </button>
            <button className="c4__cancel" onClick={cancel}>
              Start again
            </button>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main data-screen="C4">
      <div className="c4">
        <span className="c4__icon" aria-hidden="true">
          <Icon name="clock" />
        </span>
        <p className="c4__lead">Checking your payment</p>
        <p className="c4__detail">Please check your phone for the {provider} prompt.</p>
        <p className="c4__masked">{maskedPhone}</p>

        <div className="c4__options">
          <button className="c4__continue" onClick={() => setWaited(true)}>
            {waited ? 'Still waiting…' : 'Wait'}
          </button>
          <button className="c4__cancel" onClick={cancel}>
            Cancel and retry
          </button>
        </div>

        <p className="c4__foot" aria-live="polite">
          {status === 'verification_pending'
            ? 'The provider has confirmed your payment. Activating your subscription…'
            : 'Waiting for confirmation from the provider.'}
        </p>

        <p className="c4__foot">
          Didn&apos;t receive the prompt?{' '}
          <a href="mailto:support@nouhb.ke">Contact support</a>
        </p>
      </div>
    </main>
  );
}
