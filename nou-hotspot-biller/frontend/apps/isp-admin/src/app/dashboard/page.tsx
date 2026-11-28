/** I1 — ISP dashboard
 *  Route: /dashboard
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  Renders the four-column dashboard grid with the enforcement banner
 *  (I1b) when the tenant is in provisioning_blocked.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const enforcement = (sp.enforcement as string) ?? 'current';

  const metrics = {
    subscribers: 128,
    onlineRouters: 4,
    packages: 6,
    overdue: 0,
  };

  const setup = [
    { id: 'i1', label: 'Router enrolled and synced', done: true },
    { id: 'i2', label: 'Payment channel configured', done: true },
    { id: 'i3', label: 'Packages published', done: true },
    { id: 'i4', label: 'Subscribers onboarded', done: false },
  ];

  return (
    <main data-screen="I1">
      {enforcement === 'provisioning_blocked' ? (
        <div className="enforcement-banner enforcement-banner--provisioning">
          <span className="enforcement-banner__icon" aria-hidden="true">!</span>
          <h2 className="enforcement-banner__title">Provisioning blocked</h2>
          <p className="enforcement-banner__detail">
            The tenant is serving subscriptions from another provider. No new
            routers can be provisioned until it is resolved.
          </p>
          <div className="enforcement-banner__actions">
            <a className="btn btn--primary" href="/settings/enforcement">
              View enforcement
            </a>
          </div>
        </div>
      ) : null}

      <div className="app-shell__content">
        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Overview</p>
          <h1 className="app-shell__title">Dashboard</h1>
        </header>

        <div className="dashboard-grid">
          <article className="dashboard-card">
            <p className="dashboard-card__label">Subscribers</p>
            <p className="dashboard-card__value">{metrics.subscribers}</p>
            <p className="dashboard-card__sub">Active subscriptions</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">Online routers</p>
            <p className="dashboard-card__value dashboard-card__value--good">{metrics.onlineRouters}</p>
            <p className="dashboard-card__sub">Registered and synced</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">Packages</p>
            <p className="dashboard-card__value">{metrics.packages}</p>
            <p className="dashboard-card__sub">Published versions</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">Overdue</p>
            <p className="dashboard-card__value dashboard-card__value--bad">{metrics.overdue}</p>
            <p className="dashboard-card__sub">Subscribers not on track</p>
          </article>
        </div>

        <section className="card">
          <h2 className="card__title">Setup checklist</h2>
          <p className="card__desc">
            The drill board for getting a new tenant and its routers online.
          </p>
          <ul className="setup-list">
            {setup.map((item) => (
              <li key={item.id} className={`setup-list__item${item.done ? ' setup-list__item--done' : ''}`}>
                <span className="setup-list__check" aria-hidden="true">
                  {item.done ? '✓' : ''}
                </span>
                <span className="setup-list__text">{item.label}</span>
              </li>
            ))}
          </ul>
          <p className="card__meta">Last updated: {new Date().toLocaleDateString('en-KE')}</p>
        </section>
      </div>
    </main>
  );
}
