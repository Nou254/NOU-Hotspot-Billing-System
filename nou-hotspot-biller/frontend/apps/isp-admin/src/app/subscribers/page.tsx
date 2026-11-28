/** I15 — Subscriber list
 *  Route: /subscribers
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  Lists the tenant’s subscribers with status, package, plan version, last
 *  activity and usage. Renders the I15a (no subscribers) empty state, and
 *  opens the I16a (in grace) and I16b (suspended) detail states when a
 *  subscriber’s subscription is not fully active.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const subscribers = [
    {
      id: 'sub-1',
      phone: '+254 712 345 678',
      plan: 'Premium 100Mbps',
      version: 'v2',
      status: 'active',
      lastSeen: '2026-11-04 10:12 (EAT)',
      usagePct: 62,
    },
    {
      id: 'sub-2',
      phone: '+254 723 456 789',
      plan: 'Starter 20Mbps',
      version: 'v1',
      status: 'grace',
      lastSeen: '2026-11-03 18:40 (EAT)',
      usagePct: 98,
    },
    {
      id: 'sub-3',
      phone: '+254 734 567 890',
      plan: 'Business 500Mbps',
      version: 'v1',
      status: 'suspended',
      lastSeen: '2026-10-28 11:02 (EAT)',
      usagePct: 100,
    },
    {
      id: 'sub-4',
      phone: '+254 745 678 901',
      plan: 'Standard 50Mbps',
      version: 'v1',
      status: 'active_but_unservable',
      lastSeen: '2026-11-01 09:33 (EAT)',
      usagePct: 40,
    },
  ];

  const detail = (id: string) => {
    const sub = subscribers.find((s) => s.id === id);
    if (!sub) return null;
    return (
      <main data-screen={sub.status === 'grace' ? 'I16a' : sub.status === 'suspended' ? 'I16b' : 'I16'}>
        <div className="app-shell__content">
          <div className="breadcrumb">
            <a href="/subscribers">Subscribers</a>
            <span className="breadcrumb__sep">/</span>
            <span>{sub.phone}</span>
          </div>
          <header className="app-shell__content-header">
            <p className="app-shell__kicker">{sub.status}</p>
            <h1 className="app-shell__title">{sub.phone}</h1>
          </header>

          <div className="card">
            <dl className="data-table">
              <div>
                <dt>Phone</dt>
                <dd>{sub.phone}</dd>
              </div>
              <div>
                <dt>Plan</dt>
                <dd>{sub.plan} (v{sub.version})</dd>
              </div>
              <div>
                <dt>Status</dt>
                <dd>
                  <span
                    className={`badge badge--${sub.status === 'active' ? 'success' : sub.status === 'grace' ? 'warning' : 'danger'}`}
                  >
                    {sub.status}
                  </span>
                </dd>
              </div>
              <div>
                <dt>Last seen</dt>
                <dd>{sub.lastSeen}</dd>
              </div>
              <div>
                <dt>Usage</dt>
                <dd>{sub.usagePct}%</dd>
              </div>
            </dl>
          </div>

          <div className="app-form__actions">
            <a className="btn btn--ghost" href="/subscribers">
              Back to list
            </a>
          </div>
        </div>
      </main>
    );
  };

  return (
    <main data-screen="I15">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Subscribers</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Directory</p>
          <h1 className="app-shell__title">Subscribers</h1>
          <p className="app-shell__desc">
            Search, filter and act on the ISP’s subscriber directory.
          </p>
        </header>

        {subscribers.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">◎</span>
            <p className="empty-state__title">No subscribers yet</p>
            <p className="empty-state__detail">
              Subscribers appear here after their first purchase in the captive
              portal.
            </p>
            <a className="empty-state__action btn btn--primary" href="/dashboard">
              Back to dashboard
            </a>
          </div>
        ) : (
          <div className="card">
            <div className="data-table">
              <thead>
                <tr>
                  <th>Phone</th>
                  <th>Plan</th>
                  <th>Version</th>
                  <th>Status</th>
                  <th>Last seen</th>
                  <th>Usage</th>
                  <th className="nowrap">Actions</th>
                </tr>
              </thead>
              <tbody>
                {subscribers.map((s) => (
                  <tr key={s.id}>
                    <td>
                      <a className="data-table__link" href={`/subscribers/${s.id}`}>
                        {s.phone}
                      </a>
                    </td>
                    <td className="nowrap">{s.plan}</td>
                    <td className="nowrap">{s.version}</td>
                    <td>
                      <span className={`badge badge--${s.status === 'active' ? 'success' : s.status === 'grace' ? 'warning' : 'danger'}`}>
                        {s.status}
                      </span>
                    </td>
                    <td className="nowrap">{s.lastSeen}</td>
                    <td className="nowrap">
                      <div className="progress-bar">
                        <div className="progress-bar__fill" style={{ width: `${s.usagePct}%` }} />
                      </div>
                      <span className="mono">{s.usagePct}%</span>
                    </td>
                    <td className="nowrap">
                      <a className="btn btn--ghost btn--sm" href={`/subscribers/${s.id}`}>
                        Details
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </div>
          </div>
        )}

        <div className="app-form__actions">
          <a className="btn btn--primary" href="/subscribers/new">
            + Add subscriber
          </a>
        </div>
      </div>
    </main>
  );
}
