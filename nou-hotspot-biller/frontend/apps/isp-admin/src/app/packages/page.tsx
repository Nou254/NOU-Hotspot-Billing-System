/** I9 — Package list
 *  Route: /packages
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  Lists the tenant’s packages with their version, speed, cap and status.
 *  Shows the I15a (no packages) empty state when nothing is published, and
 *  the locked-version view (I10a) when a package has purchases.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const packages = [
    {
      id: 'pkg-1',
      name: 'Starter 20Mbps',
      speed: '20 Mbps',
      cap: '100GB',
      duration: '1 month',
      price: '299',
      status: 'published',
      versions: 1,
    },
    {
      id: 'pkg-2',
      name: 'Premium 100Mbps',
      speed: '100 Mbps',
      cap: 'Unlimited',
      duration: '1 month',
      price: '499',
      status: 'published',
      versions: 2,
    },
  ];

  const open = (id: string) => {
    window.location.href = `/packages/${id}/edit`;
  };

  return (
    <main data-screen="I9">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Packages</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Catalog</p>
          <h1 className="app-shell__title">Packages</h1>
          <p className="app-shell__desc">
            Manage the ISP’s published package catalog. Each package has a
            version; the first purchase locks the version.
          </p>
        </header>

        {packages.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">◎</span>
            <p className="empty-state__title">No packages published</p>
            <p className="empty-state__detail">
              Nothing is sold to subscribers yet. Create and publish a package
              to make it available on the captive portal.
            </p>
            <a className="empty-state__action btn btn--primary" href="/packages/new">
              Create package
            </a>
          </div>
        ) : (
          <div className="card">
            <div className="data-table">
              <thead>
                <tr>
                  <th>Package</th>
                  <th>Speed</th>
                  <th>Data cap</th>
                  <th>Duration</th>
                  <th>Price</th>
                  <th>Status</th>
                  <th>Versions</th>
                  <th className="nowrap">Actions</th>
                </tr>
              </thead>
              <tbody>
                {packages.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <a className="data-table__link" href={`/packages/${p.id}/edit`}>
                        {p.name}
                      </a>
                    </td>
                    <td className="nowrap">{p.speed}</td>
                    <td className="nowrap">{p.cap}</td>
                    <td className="nowrap">{p.duration}</td>
                    <td className="nowrap">{p.price}</td>
                    <td>
                      <span className="badge badge--{p.status === 'published' ? 'success' : 'neutral'}">
                        {p.status}
                      </span>
                    </td>
                    <td className="nowrap">{p.versions}</td>
                    <td className="nowrap">
                      <a className="btn btn--ghost btn--sm" href={`/packages/${p.id}/edit`}>
                        Edit
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </div>
          </div>
        )}

        <div className="app-form__actions">
          <a className="btn btn--primary" href="/packages/new">
            + New package
          </a>
        </div>
      </div>
    </main>
  );
}
