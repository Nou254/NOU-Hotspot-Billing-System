/** CP3 — Subscription detail
 *  Route: /subscription
 *  Application: customer
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/18-the-customer-portal.md
 *
 *  Shows the current package, status, period, and next billing action.
 *  Renders the CP3-a (grace) and CP3-b (suspended) state blocks when the
 *  subscription is not fully active.
 */
import { Icon } from '@nou/ui/src/components/icon';

export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const sub = {
    name: 'Premium 100Mbps',
    speed: '100 Mbps',
    cap: 'Unlimited',
    duration: '1 month',
    price: 'KES 499',
    status: 'active' as const,
    periodStart: '2026-10-05',
    periodEnd: '2026-11-05',
    graceEnd: null,
    autoRenew: true,
  };

  return (
    <main data-screen="CP3">
      <div className="cp">
        {sub.status !== 'active' ? (
          <div
            className={`cp__state-banner cp__state-banner--${sub.status}`}
            role="status"
          >
            <Icon name={sub.status === 'grace' ? 'warning' : 'paused'} size={20} />
            <div>
              <strong>
                {sub.status === 'grace'
                  ? 'Your subscription is expiring soon'
                  : 'Your service is paused'}
              </strong>
              <p>
                {sub.status === 'grace'
                  ? 'Renew now to keep your service on.'
                  : 'Renew now to restore it.'}
              </p>
            </div>
          </div>
        ) : null}

        <div className="cp__panel">
          <header className="cp__header">
            <p className="cp__kicker">Subscription</p>
            <h1 className="cp__title">Your subscription</h1>
          </header>

          <div className="cp__summary">
            <p>
              <span className="cp__summary-label">Plan</span>
              <span className="cp__summary-value">{sub.name}</span>
            </p>
            <p>
              <span className="cp__summary-label">Speed</span>
              <span className="cp__summary-value">{sub.speed}</span>
            </p>
            <p>
              <span className="cp__summary-label">Data cap</span>
              <span className="cp__summary-value">{sub.cap}</span>
            </p>
            <p>
              <span className="cp__summary-label">Duration</span>
              <span className="cp__summary-value">{sub.duration}</span>
            </p>
            <p>
              <span className="cp__summary-label">Price</span>
              <span className="cp__summary-value">{sub.price}</span>
            </p>
            <p>
              <span className="cp__summary-label">Status</span>
              <span
                className={`cp__summary-value cp__summary-value--${sub.status === 'active' ? 'active' : sub.status === 'grace' ? 'grace' : 'suspended'}`}
              >
                {sub.status === 'active'
                  ? 'Active'
                  : sub.status === 'grace'
                    ? 'In grace'
                    : 'Paused'}
              </span>
            </p>
            <p>
              <span className="cp__summary-label">Period</span>
              <span className="cp__summary-value">
                {sub.periodStart} to {sub.periodEnd}
              </span>
            </p>
            <p>
              <span className="cp__summary-label">Renewal</span>
              <span className="cp__summary-value">
                {sub.autoRenew ? 'Auto-renew' : 'Manual'}
              </span>
            </p>
          </div>

          <div className="cp__actions">
            <a className="cp__link" href="/renew">
              Renew
            </a>
            <a className="cp__link" href="/payments">
              View payments
            </a>
            <a className="cp__link" href="/support">
              Help
            </a>
          </div>
        </div>
      </div>
    </main>
  );
}
