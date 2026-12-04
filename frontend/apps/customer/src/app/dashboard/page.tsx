/** CP2 — Dashboard
 *  Route: /dashboard
 *  Application: customer
 *  Specification: docs/chapters/18-the-customer-portal.md
 *
 *  The subscriber's home. The subscription state drives the banner: CP2a
 *  (grace) or CP2b (suspended) replace the neutral summary when the
 *  subscription is not fully active.
 */

import { Icon } from '@nou/ui/src/components/icon';

type SubscriptionStatus =
  | 'pending_activation'
  | 'active'
  | 'grace'
  | 'suspended'
  | 'ended'
  | 'active_but_unservable';

const DEMO = {
  tenant: 'SafariNet ISP',
  subscriber: { name: 'Jamila Otieno', phone: '+254 712 345 678' },
  subscription: {
    status: 'active' as SubscriptionStatus,
    plan: 'Premium 100Mbps',
    speed: '100 Mbps',
    cap: 'Unlimited',
    price: 'KES 499',
    currentPeriodEnd: '2026-12-05',
    graceEndsAt: null as string | null,
    usagePct: 62,
    autoRenew: true,
  },
  recent: [
    { id: 'p2', date: '2026-11-05', amount: 'KES 499', method: 'M-Pesa', status: 'paid' },
    { id: 'p1', date: '2026-10-05', amount: 'KES 499', method: 'M-Pesa', status: 'paid' },
  ],
};

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ tenant?: string; status?: string }>;
}) {
  const query = await searchParams;
  const status = (query.status as SubscriptionStatus | undefined) ?? DEMO.subscription.status;
  const tenant = query.tenant ?? 'demo';

  const isGrace = status === 'grace';
  const isSuspended = status === 'suspended' || status === 'ended';
  const needsAttention = isGrace || isSuspended;

  return (
    <main data-screen="CP2">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">{DEMO.tenant}</p>
          <h1 className="cp__title">Hello, {DEMO.subscriber.name.split(' ')[0]}</h1>
        </header>

        {isGrace ? (
          // ── CP2a: grace ───────────────────────────────────────────────
          <div className="cp__state-banner cp__state-banner--grace" role="status">
            <Icon name="warning" size={20} />
            <div>
              <strong>Your subscription has expired</strong>
              <p>
                You have until {DEMO.subscription.currentPeriodEnd} before your
                service pauses. Renew now to keep your connection.
              </p>
              <p>
                <a href={`/renew?tenant=${tenant}`}>Renew now</a>
              </p>
            </div>
          </div>
        ) : null}

        {isSuspended ? (
          // ── CP2b: suspended ───────────────────────────────────────────
          <div className="cp__state-banner cp__state-banner--suspended" role="alert">
            <Icon name="paused" size={20} />
            <div>
              <strong>Your service is paused</strong>
              <p>Renew your subscription to restore your connection.</p>
              <p>
                <a href={`/renew?tenant=${tenant}`}>Renew now</a>
              </p>
            </div>
          </div>
        ) : null}

        <section className="cp__panel">
          <div className="cp__summary">
            <p>
              <span className="cp__summary-label">Plan</span>
              <span className="cp__summary-value">{DEMO.subscription.plan}</span>
            </p>
            <p>
              <span className="cp__summary-label">Status</span>
              <span
                className={`cp__summary-value cp__summary-value--${
                  isSuspended ? 'suspended' : isGrace ? 'grace' : 'active'
                }`}
              >
                {isSuspended ? 'Paused' : isGrace ? 'In grace' : 'Active'}
              </span>
            </p>
            <p>
              <span className="cp__summary-label">Renews</span>
              <span className="cp__summary-value">{DEMO.subscription.currentPeriodEnd}</span>
            </p>
            <p>
              <span className="cp__summary-label">Speed</span>
              <span className="cp__summary-value">{DEMO.subscription.speed}</span>
            </p>
            <p>
              <span className="cp__summary-label">Data</span>
              <span className="cp__summary-value">{DEMO.subscription.cap}</span>
            </p>
            <p>
              <span className="cp__summary-label">Billing</span>
              <span className="cp__summary-value">
                {DEMO.subscription.price} · {DEMO.subscription.autoRenew ? 'auto-renew' : 'manual'}
              </span>
            </p>
          </div>

          <div className="cp__actions">
            <a className="button button--primary" href={`/renew?tenant=${tenant}`}>
              {needsAttention ? 'Renew now' : 'Renew early'}
            </a>
            <a className="button button--secondary" href="/subscription">
              Subscription details
            </a>
          </div>
        </section>

        <section className="cp__panel">
          <h2 className="cp__title" style={{ fontSize: 'var(--font-size-lg)' }}>
            Recent payments
          </h2>
          <ul className="cp__payments-list">
            {DEMO.recent.map((payment) => (
              <li className="cp__payment" key={payment.id}>
                <div className="cp__payment-head">
                  <span className="cp__payment-method">{payment.method}</span>
                  <span className="cp__payment-status cp__payment-status--success">Paid</span>
                </div>
                <p className="cp__payment-amount" style={{ marginTop: 0 }}>
                  {payment.amount}
                </p>
                <p className="cp__payment-date">{payment.date}</p>
                <a className="cp__payment-receipt" href={`/payments/${payment.id}`}>
                  View receipt
                </a>
              </li>
            ))}
          </ul>
          <div className="cp__actions">
            <a className="cp__link" href="/payments">
              See all payments
            </a>
          </div>
        </section>

        <div className="cp__actions">
          <a className="cp__link" href="/devices">
            Devices
          </a>
          <a className="cp__link" href="/payment-methods">
            Payment methods
          </a>
          <a className="cp__link" href="/support">
            Support
          </a>
        </div>
      </div>
    </main>
  );
}
