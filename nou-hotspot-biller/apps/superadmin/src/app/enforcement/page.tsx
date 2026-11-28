 export default async function Page({ searchParams }: { searchParams: Record<string, string | string[] | undefined> }) {
  const sp = await searchParams;

  const tenants = [
    {
      id: 'safarinet',
      name: 'SafariNet ISP',
      status: 'current' as const,
      policy: '100% payment before next period',
      due: '2026-11-08',
      subs: 124,
      action: 'None',
    },
    {
      id: 'maendeleo-net',
      name: 'Maendeleo Net',
      status: 'provisioning_blocked' as const,
      policy: 'Lease end at 2026-11-15',
      due: '2026-11-01',
      subs: 41,
      action: 'Suspend all provisioning',
    },
  ];

  return (
    <main data-screen="S11">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Enforcement</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Enforcement</p>
          <h1 className="app-shell__title">Enforcement queue</h1>
          <p className="app-shell__desc">
            The platform enforces the ISP's service terms. This queue
            drives the actions for each tenant.
          </p>
        </header>

        {tenants.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">*</span>
            <p className="empty-state__title">No tenants under enforcement</p>
            <p className="empty-state__detail">
              Every tenant has a status here. When a tenant fails to pay, the
              enforcement engine drives the outcome.
            </p>
            <a className="empty-state__action btn btn--primary" href="/tenants">
              View tenants
            </a>
          </div>
        ) : (
          <div className="card">
            <div className="data-table">
              <table>
              <thead>
                <tr>
                  <th>Tenant</th>
                  <th>Status</th>
                  <th>Policy</th>
                  <th>Due</th>
                  <th>Subscribers</th>
                  <th className="nowrap">Action</th>
                </tr>
              </thead>
              <tbody>
                {tenants.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <a className="data-table__link" href={`/tenants/${t.id}`}>
                        {t.name}
                      </a>
                    </td>
                    <td>
                      <span className={`badge badge--${t.status === 'current' ? 'success' : 'warning'}`}>
                        {t.status}
                      </span>
                    </td>
                    <td>{t.policy}</td>
                    <td className="nowrap">{t.due}</td>
                    <td className="nowrap">{t.subs}</td>
                    <td className="nowrap">
                      <a className="btn btn--ghost btn--sm" href={`/tenants/${t.id}/enforcement`}>
                        {t.action}
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
          </div>
        )}

        <section className="card">
          <h2 className="card__title">Enforcement calendar</h2>
          <p className="card__desc">
            The scheduled enforcement actions over the next 90 days.
          </p>
          <div className="data-table">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Tenant</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="nowrap">2026-11-08</td>
                  <td>SafariNet ISP</td>
                  <td>Issue overdue notice</td>
                </tr>
                <tr>
                  <td className="nowrap">2026-11-15</td>
                  <td>Maendeleo Net</td>
                  <td>Suspend provisioning</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </main>
  );
}

/** S11 - Enforcement queue
 *  Route: /enforcement
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The enforcement board: the per-tenant enforcement status, the deadlines
 *  and the actions the platform can take. Renders the S11a (no tenants)
 *  state when the platform has no tenants to enforce.
 */