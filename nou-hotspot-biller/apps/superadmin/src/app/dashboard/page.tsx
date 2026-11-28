/** S1 — Superadmin dashboard
 *  Route: /dashboard
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The platform homepage: four metric cards, the setup checklist for a new
 *  tenant and the audit trail, and the S1a (no tenants) empty state when the
 *  platform has no tenants yet.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const metrics = {
    tenants: 2,
    subscribers: 842,
    overdue: 9,
    revenues: 'KES 412,000',
  };

  const checklists = [
    { id: 's1', label: 'Review the tenancies and their tenants', done: true },
    { id: 's2', label: 'Check the enforcement queue', done: false },
    { id: 's3', label: 'Review the at-risk queue', done: false },
  ];

  return (
    <main data-screen="S1">
      <div className="app-shell__content">
        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Platform</p>
          <h1 className="app-shell__title">Dashboard</h1>
          <p className="app-shell__desc">
            Platform-wide overview: tenancies, subscribers, overdue accounts and
            revenue. Drill into each tenant from here.
          </p>
        </header>

        <div className="dashboard-grid">
          <article className="dashboard-card">
            <p className="dashboard-card__label">Tenants</p>
            <p className="dashboard-card__value">{metrics.tenants}</p>
            <p className="dashboard-card__sub">Active ISP accounts</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">Subscribers</p>
            <p className="dashboard-card__value">{metrics.subscribers}</p>
            <p className="dashboard-card__sub">Total subscriber accounts</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">Overdue</p>
            <p className="dashboard-card__value">{metrics.overdue}</p>
            <p className="dashboard-card__sub">Needs attention</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">Revenue</p>
            <p className="dashboard-card__value">{metrics.revenues}</p>
            <p className="dashboard-card__sub">Platform collections (KSh)</p>
          </article>
        </div>

        <section className="card">
          <h2 className="card__title">Setup checklist</h2>
          <p className="card__desc">
            The drill board for the platform. These are the activities the
            platform team runs each quarter.
          </p>
          <ul className="setup-list">
            {checklists.map((item) => (
              <li key={item.id} className={`setup-list__item${item.done ? ' setup-list__item--done' : ''}`}>
                <span className="setup-list__check" aria-hidden="true">
                  {item.done ? '✓' : ''}
                </span>
                <span className="setup-list__text">
                  <span className="setup-list__label">{item.label}</span>
                  <span className="setup-list__hint">End-to-end check</span>
                </span>
              </li>
            ))}
          </ul>
        </section>

        <section className="card">
          <h2 className="card__title">Recent activity</h2>
          <p className="card__desc">
            Audit log events from the last 24 hours.
          </p>
          <div className="data-table">
            <table>
              <thead>
                <tr>
                  <th>Actor</th>
                  <th>Action</th>
                  <th>When</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="mono">ops@nouhb.ke</td>
                  <td>Updated global settings</td>
                  <td className="nowrap">2026-11-04 16:22 EAT</td>
                </tr>
                <tr>
                  <td className="mono">superadmin@nouhb.ke</td>
                  <td>Closed period 2026-10</td>
                  <td className="nowrap">2026-11-03 11:05 EAT</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </main>
  );
}
