/** CP3 — My subscription
 * Route: /subscription
 * Application: customer
 * Specification: docs/chapters/18-the-customer-portal.md
 *
 * Shows the subscriber's current subscription, renewal date and actions.
 */

import { serverApi, formatKes, formatNairobi } from '@nou/ui/src/server/api';
import { Badge } from '@nou/ui/src/components/badge';
import { Button } from '@nou/ui/src/components/button';

type Subscription = {
  state: string;
  package_name: string;
  price_minor: number;
  period_start: string;
  period_end: string;
  grace_ends_at: string | null;
  data_cap_mb: number | null;
  usage_bytes: number;
};

type ProfileResponse = {
  subscription: Subscription | null;
  subscriber: {
    msisdn: string;
    name: string | null;
  };
};

export default async function Page() {
  const profile = await serverApi<ProfileResponse>('customer/profile');
  const sub = profile?.subscription;
  const subscriber = profile?.subscriber;

  if (!sub) {
    return (
      <main data-screen="CP3">
        <div className="auth" style={{ maxWidth: 480, margin: 'var(--space-5) auto' }}>
          <header className="auth__header">
            <p className="auth__kicker">My account</p>
            <h1 className="auth__title">No active subscription</h1>
          </header>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: 'var(--space-4)' }}>
            You don't have an active subscription. Join your ISP's Wi-Fi and
            purchase a plan from the hotspot page.
          </p>
          <div style={{ marginTop: 'var(--space-5)', display: 'flex', gap: 'var(--space-3)' }}>
            <Button href="/renew">Buy a plan</Button>
          </div>
        </div>
      </main>
    );
  }

  const stateVariant = sub.state === 'active' ? 'success' :
    sub.state === 'grace' ? 'warning' : 'danger';
  const usagePercent = sub.data_cap_mb
    ? Math.min(100, Math.round((sub.usage_bytes / (sub.data_cap_mb * 1024 * 1024)) * 100))
    : 0;

  return (
    <main data-screen="CP3">
      <div className="auth" style={{ maxWidth: 480, margin: 'var(--space-5) auto' }}>
        <header className="auth__header">
          <p className="auth__kicker">My account</p>
          <h1 className="auth__title">My subscription</h1>
        </header>

        {sub.state !== 'active' ? (
          <div className="enforcement-banner" style={{ marginTop: 'var(--space-4)' }}>
            <span className="enforcement-banner__icon" aria-hidden="true">!</span>
            <h2 className="enforcement-banner__title">
              {sub.state === 'grace' ? 'Subscription in grace period' : 'Subscription suspended'}
            </h2>
            <p className="enforcement-banner__detail">
              {sub.state === 'grace'
                ? `Your subscription expires on ${formatNairobi(sub.period_end)}. Renew to keep access.`
                : 'Your subscription has been suspended due to non-payment. Renew to restore access.'}
            </p>
          </div>
        ) : null}

        <div className="card" style={{ marginTop: 'var(--space-4)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <p style={{ color: 'var(--color-text-muted)', fontSize: 'var(--font-size-sm)' }}>Current plan</p>
              <h2 style={{ margin: 'var(--space-1) 0' }}>{sub.package_name}</h2>
            </div>
            <Badge variant={stateVariant}>{sub.state}</Badge>
          </div>

          <dl style={{ marginTop: 'var(--space-4)', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-3)' }}>
            <div>
              <dt style={{ color: 'var(--color-text-muted)', fontSize: 'var(--font-size-sm)' }}>Price</dt>
              <dd className="mono" style={{ fontWeight: 'var(--font-weight-semibold)' }}>{formatKes(sub.price_minor)}</dd>
            </div>
            <div>
              <dt style={{ color: 'var(--color-text-muted)', fontSize: 'var(--font-size-sm)' }}>Renewal</dt>
              <dd>{sub.state === 'active' ? formatNairobi(sub.period_end) : '—'}</dd>
            </div>
            {sub.data_cap_mb ? (
              <div>
                <dt style={{ color: 'var(--color-text-muted)', fontSize: 'var(--font-size-sm)' }}>Data cap</dt>
                <dd>{(sub.data_cap_mb / 1000).toFixed(0)} GB</dd>
              </div>
            ) : null}
            <div>
              <dt style={{ color: 'var(--color-text-muted)', fontSize: 'var(--font-size-sm)' }}>Usage</dt>
              <dd>{usagePercent}%</dd>
            </div>
          </dl>

          <div style={{ marginTop: 'var(--space-4)' }}>
            <div className="progress-bar" style={{ height: 8 }}>
              <div
                className="progress-bar__fill"
                style={{
                  width: `${usagePercent}%`,
                  background: usagePercent > 90 ? 'var(--color-status-danger)' : 'var(--color-action-primary)',
                }}
              />
            </div>
          </div>
        </div>

        <div style={{ marginTop: 'var(--space-4)', display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          <Button href={`/renew?package=${encodeURIComponent(sub.package_name)}`}>
            Renew subscription
          </Button>
          <Button variant="ghost" href="/devices">
            Manage devices
          </Button>
        </div>
      </div>
    </main>
  );
}

