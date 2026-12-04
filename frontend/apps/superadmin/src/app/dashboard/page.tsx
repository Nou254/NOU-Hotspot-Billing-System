/** S1 — Superadmin dashboard
 *  Route: /dashboard
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The platform homepage: four metric cards, the setup checklist for a new
 *  tenant and the audit trail, and the S1a (no tenants) empty state when the
 *  platform has no tenants yet.
 */

import { formatKes, serverApi } from "@nou/ui/src/server/api";

type Dashboard = {
  tenants: Record<string, number>;
  billed_minor: number;
  collected_minor: number;
  outstanding_minor: number;
  overdue_invoices: number;
};

type TenantRow = { subscribers: number | null };

export default async function Page() {
  const [dashboard, tenants] = await Promise.all([
    serverApi<Dashboard>("superadmin/dashboard"),
    serverApi<{ items: TenantRow[] }>("superadmin/tenants"),
  ]);

  const activeTenants = dashboard?.tenants.active ?? 0;
  const subscribers = (tenants?.items ?? []).reduce(
    (total, tenant) => total + (tenant.subscribers ?? 0),
    0,
  );

  const metrics = {
    tenants: activeTenants,
    subscribers,
    overdue: dashboard?.overdue_invoices ?? 0,
    revenues: formatKes(dashboard?.collected_minor ?? 0),
  };

  const checklists = [
    { id: "s1", label: "Review the tenancies and their tenants", done: activeTenants > 0 },
    { id: "s2", label: "Check the enforcement queue", done: metrics.overdue === 0 },
    {
      id: "s3",
      label: "Review open platform invoices",
      done: (dashboard?.outstanding_minor ?? 0) === 0,
    },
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
            <p className="dashboard-card__sub">Invoices past their due date</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">Revenue</p>
            <p className="dashboard-card__value">{metrics.revenues}</p>
            <p className="dashboard-card__sub">
              Collected of {formatKes(dashboard?.billed_minor ?? 0)} billed
            </p>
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
              <li
                key={item.id}
                className={`setup-list__item${item.done ? " setup-list__item--done" : ""}`}
              >
                <span className="setup-list__check" aria-hidden="true">
                  {item.done ? "✓" : ""}
                </span>
                <span className="setup-list__text">
                  <span className="setup-list__label">{item.label}</span>
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </main>
  );
}
