/** S2 - Tenant list
 *  Route: /tenants
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  Lists every tenant with its status, subscriber count and the shutdown
 *  deadline. The S2a (no tenants) state renders when the platform has no
 *  tenants, and S2b (a tenant is shutting down) applies to the at-risk row.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const tenants = [
    {
      id: 'safarinet',
      name: 'SafariNet ISP',
      status: 'active' as const,
      subs: 124,
      shutdown: '2027-01-15',
    },
    {
      id: 'maendeleo-net',
      name: 'Maendeleo Net',
      status: 'suspended' as const,
      subs: 41,
      shutdown: null,
    },
  ];

  return (
    <main data-screen="S2">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Tenants</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Tenants</p>
          <h1 className="app-shell__title">Tenants</h1>
          <p className="app-shell__desc">
            Every ISP account. The status, subscriber count and the shutdown
            window for each.
          </p>
        </header>

        {tenants.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">*</span>
            <p className="empty-state__title">No tenants yet</p>
            <p className="empty-state__detail">
              A tenant is created when an ISP signs up for the platform.
              Superadmins can create one manually from the onboarding flow.
            </p>
            <a className="empty-state__action btn btn--primary" href="/tenants/onboard">
              Create a tenant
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
                  <th>Subscribers</th>
                  <th>Shutdown deadline</th>
                  <th className="nowrap">Actions</th>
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
                      <span className={`badge badge--${t.status === 'active' ? 'success' : 'danger'}`}>
                        {t.status}
                      </span>
                    </td>
                    <td className="nowrap">{t.subs}</td>
                    <td className="nowrap">
                      {t.shutdown ? new Date(t.shutdown).toLocaleDateString('en-KE') : '-'}
                    </td>
                    <td className="nowrap">
                      <a className="btn btn--ghost btn--sm" href={`/tenants/${t.id}`}>
                        Manage
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
          </div>
        )}

        <div className="app-form__actions">
          <a className="btn btn--primary" href="/tenants/onboard">
            + Onboard a tenant
          </a>
        </div>
      </div>
    </main>
  );
}

