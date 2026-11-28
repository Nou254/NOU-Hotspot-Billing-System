/** I16 — Subscriber detail
 *  Route: /subscribers/:id
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  The subscriber’s operational detail: overview, devices, transactions,
 *  notification and role history. Renders the I1b (provisioning_blocked)
 *  banner when the tenant is blocked, and opens the I16a / I16b states
 *  flagged in the list.
 */ export default async function Page({
  params,
  searchParams,
}: {
  params: { id: string };
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const { id } = await params;
  const sp = await searchParams;

  const enforcement = (sp.enforcement as string) ?? 'current';

  const subscriber = {
    id,
    phone: '+254 712 345 678',
    name: 'Jamila Otieno',
    email: 'jamila@example.com',
    status: 'active' as 'active' | 'grace' | 'suspended' | 'expired',
    plan: 'Premium 100Mbps',
    version: 'v2',
    started: '2026-10-05',
    expires: '2026-11-05',
  };

  const tabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'devices', label: 'Devices & sessions' },
    { id: 'transactions', label: 'Transactions' },
    { id: 'notifications', label: 'Notifications' },
    { id: 'roles', label: 'Roles' },
  ];

  const active = subscriber.status === 'active';

  return (
    <main data-screen={active ? 'I16' : subscriber.status === 'grace' ? 'I16a' : 'I16b'}>
      {enforcement === 'provisioning_blocked' ? (
        <div className="enforcement-banner enforcement-banner--provisioning">
          <span className="enforcement-banner__icon" aria-hidden="true">!</span>
          <h2 className="enforcement-banner__title">Provisioning blocked</h2>
          <p className="enforcement-banner__detail">
            The tenant is serving subscriptions from another provider. New
            actions on this subscriber are disabled until it is resolved.
          </p>
          <div className="enforcement-banner__actions">
            <a className="btn btn--primary" href="/settings/enforcement">
              View enforcement
            </a>
          </div>
        </div>
      ) : null}

      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/subscribers">Subscribers</a>
          <span className="breadcrumb__sep">/</span>
          <a href={`/subscribers/${id}`}>{subscriber.phone}</a>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">
            {subscriber.status}
          </p>
          <h1 className="app-shell__title">{subscriber.phone}</h1>
          <p className="app-shell__desc">{subscriber.name}</p>
        </header>

        <div className="card">
          <dl className="data-table">
            <div>
              <dt>Name</dt>
              <dd>{subscriber.name}</dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>{subscriber.email}</dd>
            </div>
            <div>
              <dt>Status</dt>
              <dd>
                <span
                  className={`badge badge--${subscriber.status === 'active' ? 'success' : subscriber.status === 'grace' ? 'warning' : 'danger'}`}
                >
                  {subscriber.status}
                </span>
              </dd>
            </div>
            <div>
              <dt>Plan</dt>
              <dd>
                {subscriber.plan} <span className="mono">v{subscriber.version}</span>
              </dd>
            </div>
            <div>
              <dt>Started</dt>
              <dd>{subscriber.started}</dd>
            </div>
            <div>
              <dt>Expires</dt>
              <dd>{subscriber.expires}</dd>
            </div>
            <div>
              <dt>Usage</dt>
              <dd>62% this period</dd>
            </div>
          </dl>
        </div>

        <div className="app-form__actions">
          <div className="btn-group">
            {tabs.map((t) => (
              <a
                key={t.id}
                className="btn btn--ghost btn--sm"
                href={`#${t.id}`}
              >
                {t.label}
              </a>
            ))}
          </div>
        </div>

        <section id="overview" className="card">
          <h3 className="card__title">Overview</h3>
          <p className="card__desc">
            Active subscription. Renews automatically on {subscriber.expires}.
          </p>
        </section>

        <section id="devices" className="card">
          <h3 className="card__title">Devices &amp; sessions</h3>
          <p className="card__desc">
            {active
              ? 'Two devices signed in. One is offline.'
              : 'Sessions are not available while the subscription is not active.'}
          </p>
        </section>

        <section id="transactions" className="card">
          <h3 className="card__title">Transactions (last 5)</h3>
          <p className="card__desc">
            {active ? 'Purchase and renewal activity is visible here.' : 'No transactions while suspended.'}
          </p>
          <div className="data-table">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Reference</th>
                  <th>Amount</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>2026-11-04</td>
                  <td className="mono">pkg_8f3a</td>
                  <td className="nowrap">KES 499</td>
                  <td>
                    <span className="badge badge--success">Paid</span>
                  </td>
                </tr>
                <tr>
                  <td>2026-10-05</td>
                  <td className="mono">pkg_4b21</td>
                  <td className="nowrap">KES 499</td>
                  <td>
                    <span className="badge badge--success">Paid</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section id="notifications" className="card">
          <h3 className="card__title">Notifications</h3>
          <p className="card__desc">
            {active
              ? 'No overdue reminders. Last reminder accepted by email.'
              : 'No delivery history for a non-active subscription.'}
          </p>
          <div className="data-table">
            <table>
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Channel</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Expiry</td>
                  <td>Email</td>
                  <td>
                    <span className="badge badge--success">Accepted</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </main>
  );
}
