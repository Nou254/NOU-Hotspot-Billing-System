/** S6 - Plan catalog
 *  Route: /plans
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The platform's plan catalog with the base subscription price, the
 *  per-subscriber overage, and the version status. Renders the S6a (no
 *  plans) state when the catalog is empty.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const plans = [
    {
      id: 'ppl-basic',
      name: 'Platform pay-per-link',
      base: 990,
      overage: 8.5,
      currency: 'KES',
      priceUnit: 'per subscriber per period',
      status: 'published',
    },
    {
      id: 'ppl-enterprise',
      name: 'Enterprise',
      base: 2500,
      overage: 0,
      currency: 'KES',
      priceUnit: 'per subscriber per period',
      status: 'published',
    },
  ];

  return (
    <main data-screen="S6">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Plans</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Catalog</p>
          <h1 className="app-shell__title">Plan catalog</h1>
          <p className="app-shell__desc">
            The platform's priced plans. Each plan has a base subscription plus
            an optional per-subscriber overage.
          </p>
        </header>

        {plans.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">*</span>
            <p className="empty-state__title">No plans published yet</p>
            <p className="empty-state__detail">
              Create the first plan so tenants can subscribe their
              subscribers.
            </p>
            <a className="empty-state__action btn btn--primary" href="/plans/new">
              Add plan
            </a>
          </div>
        ) : (
          <div className="card">
            <div className="data-table">
              <table>
              <thead>
                <tr>
                  <th>Plan</th>
                  <th>Base subscription</th>
                  <th>Overage</th>
                  <th>Price unit</th>
                  <th>Status</th>
                  <th className="nowrap">Actions</th>
                </tr>
              </thead>
              <tbody>
                {plans.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <a className="data-table__link" href={`/plans/${p.id}`}>
                        {p.name}
                      </a>
                    </td>
                    <td className="nowrap">
                      {p.currency} {p.base}
                    </td>
                    <td className="nowrap">
                      {p.overage !== undefined ? `${p.currency} ${p.overage}/sub` : 'Fixed'}
                    </td>
                    <td className="nowrap">{p.priceUnit}</td>
                    <td>
                      <span className="badge badge--success">{p.status}</span>
                    </td>
                    <td className="nowrap">
                      <a className="btn btn--ghost btn--sm" href={`/plans/${p.id}/versions`}>
                        Versions
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="data-table">
            <table>
              <thead>
                <tr>
                  <th>Plan</th>
                  <th>Base subscription</th>
                  <th>Overage</th>
                  <th>Price unit</th>
                  <th>Status</th>
                  <th className="nowrap">Actions</th>
                </tr>
              </thead>
              <tbody>
                {plans.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <a className="data-table__link" href={`/plans/${p.id}`}>
                        {p.name}
                      </a>
                    </td>
                    <td className="nowrap">
                      {p.currency} {p.base}
                    </td>
                    <td className="nowrap">
                      {p.overage !== undefined ? `${p.currency} ${p.overage}/sub` : 'Fixed'}
                    </td>
                    <td className="nowrap">{p.priceUnit}</td>
                    <td>
                      <span className="badge badge--success">{p.status}</span>
                    </td>
                    <td className="nowrap">
                      <a className="btn btn--ghost btn--sm" href={`/plans/${p.id}/versions`}>
                        Versions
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
          <a className="btn btn--primary" href="/plans/new">
            + Add plan
          </a>
        </div>
      </div>
    </main>
  );
}

