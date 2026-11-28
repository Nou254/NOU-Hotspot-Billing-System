/** S3 — Tenant detail
 *  Route: /tenants/:id
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The tenant’s detail: billing identity, contact, status, subscriber
 *  count, enforcement status and the shutdown window. Renders the S3 (past
 *  its shutdown) state when the deadline has passed.
 */
import { Icon } from '@nou/ui/src/components/icon';

export default async function Page({
  params,
  searchParams,
}: {
  params: { id: string };
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const { id } = await params;
  const sp = await searchParams;

  const tenant = {
    id,
    name: 'SafariNet ISP',
    status: 'active' as const,
    subs: 124,
    contact: { email: 'admin@safarinet.co.ke', phone: '+254 700 000 000' },
    shutdown: '2027-01-15',
  };

  const past = tenant.shutdown ? new Date(tenant.shutdown) < new Date() : false;

  const subCount = tenant.subs;

  const blocks = [
    { label: 'Subscriptions', value: subCount.toString() },
    { label: 'Revenue (KSh)', value: 'KES 0' },
    { label: 'Pending invoices', value: '0' },
    { label: 'Enforcement', value: 'Current' },
  ];

  return (
    <main data-screen={past ? 'S3' : 'S3'}>
      {past ? (
        // ── S3: tenant is shutting down ────────────────────────────────
        <div className="empty-state">
          <span className="empty-state__icon" aria-hidden="true">
            <Icon name="warning" />
          </span>
          <p className="empty-state__title">This tenant is past its shutdown date</p>
          <p className="empty-state__detail">
            {tenant.name} was scheduled to stop serving subscribers on{' '}
            {tenant.shutdown ? new Date(tenant.shutdown).toLocaleDateString('en-KE') : '—'}.
            Review the enforcement record before taking any action.
          </p>
          <a className="empty-state__action btn btn--ghost" href="/tenants">
            Back to tenants
          </a>
        </div>
      ) : (
        <div className="app-shell__content">
          <div className="breadcrumb">
            <a href="/tenants">Tenants</a>
            <span className="breadcrumb__sep">/</span>
            <a href={`/tenants/${id}`}>{tenant.name}</a>
          </div>

          <header className="app-shell__content-header">
            <p className="app-shell__kicker">{tenant.status}</p>
            <h1 className="app-shell__title">{tenant.name}</h1>
            <p className="app-shell__desc">
              {tenant.contact.email} · {tenant.contact.phone}
            </p>
          </header>

          <div className="card">
            <dl className="data-table">
              <div>
                <dt>Status</dt>
                <dd>
                  <span className={`badge badge--${tenant.status === 'active' ? 'success' : 'danger'}`}>
                    {tenant.status}
                  </span>
                </dd>
              </div>
              <div>
                <dt>Subscribers</dt>
                <dd>{subCount}</dd>
              </div>
              <div>
                <dt>Last invoice</dt>
                <dd>
                  <span className="mono">INV-2026-11-0001</span>
                </dd>
              </div>
              <div>
                <dt>Period end</dt>
                <dd>2026-11-30</dd>
              </div>
              <div>
                <dt>Shutdown deadline</dt>
                <dd>
                  {tenant.shutdown
                    ? new Date(tenant.shutdown).toLocaleDateString('en-KE')
                    : '—'}
                </dd>
              </div>
            </dl>
          </div>

          <section className="card">
            <h3 className="card__title">Summary</h3>
            <div className="data-table">
              <table>
                <thead>
                  <tr>
                    <th>Metric</th>
                    <th>Value</th>
                  </tr>
                </thead>
                <tbody>
                  {blocks.map((b) => (
                    <tr key={b.label}>
                      <td>{b.label}</td>
                      <td className="nowrap">{b.value}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="card">
            <h3 className="card__title">Contact</h3>
            <dl className="data-table">
              <div>
                <dt>Email</dt>
                <dd>{tenant.contact.email}</dd>
              </div>
              <div>
                <dt>Phone</dt>
                <dd>{tenant.contact.phone}</dd>
              </div>
            </dl>
          </section>
        </div>
      )}
    </main>
  );
}
