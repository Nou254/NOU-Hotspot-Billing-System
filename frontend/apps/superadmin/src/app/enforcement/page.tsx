/** S11 - Enforcement queue
 *  Route: /enforcement
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The enforcement board: the per-tenant enforcement status, the deadlines
 *  and the actions the platform can take. Renders the S11a (no tenants)
 *  state when the platform has no tenants to enforce.
 */

import { formatNairobi, serverApi } from "@nou/ui/src/server/api";

type Tenant = {
  id: string;
  name: string;
  subdomain: string;
  status: string;
  plan_name: string | null;
  subscribers: number | null;
  next_invoice_due_at: string | null;
};

type Invoice = {
  id: string;
  tenant_name: string;
  status: string;
  total_minor: number;
  amount_paid_minor: number;
  due_at: string;
};

export default async function Page() {
  const [tenantResponse, invoiceResponse] = await Promise.all([
    serverApi<{ items: Tenant[] }>("superadmin/tenants"),
    serverApi<{ items: Invoice[] }>("superadmin/invoices"),
  ]);

  const tenants = tenantResponse?.items ?? [];
  const invoices = invoiceResponse?.items ?? [];
  const now = Date.now();

  const rows = tenants.map((tenant) => {
    const overdue = invoices.filter(
      (invoice) =>
        invoice.tenant_name === tenant.name &&
        invoice.status !== "paid" &&
        invoice.status !== "void" &&
        new Date(invoice.due_at).getTime() < now,
    );
    const blocked = tenant.status === "suspended" || overdue.length > 0;
    return {
      id: tenant.id,
      name: tenant.name,
      status: blocked ? "provisioning_blocked" : "current",
      policy: tenant.plan_name
        ? `${tenant.plan_name} · payment before next period`
        : "Payment before next period",
      due: tenant.next_invoice_due_at,
      subs: tenant.subscribers,
      action: blocked ? "Suspend all provisioning" : "None",
    };
  });

  const calendar = invoices
    .filter(
      (invoice) =>
        invoice.status !== "paid" &&
        invoice.status !== "void" &&
        new Date(invoice.due_at).getTime() >= now,
    )
    .sort((a, b) => a.due_at.localeCompare(b.due_at))
    .slice(0, 10);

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

        {rows.length === 0 ? (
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
                  {rows.map((row) => (
                    <tr key={row.id}>
                      <td>
                        <a className="data-table__link" href={`/tenants/${row.id}`}>
                          {row.name}
                        </a>
                      </td>
                      <td>
                        <span
                          className={`badge badge--${
                            row.status === "current" ? "success" : "warning"
                          }`}
                        >
                          {row.status.replace(/_/g, " ")}
                        </span>
                      </td>
                      <td>{row.policy}</td>
                      <td className="nowrap">{formatNairobi(row.due)}</td>
                      <td className="nowrap">{row.subs ?? "—"}</td>
                      <td className="nowrap">
                        <a
                          className="btn btn--ghost btn--sm"
                          href={`/tenants/${row.id}`}
                        >
                          {row.action}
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
            Unpaid platform invoices and the date each falls due.
          </p>
          {calendar.length === 0 ? (
            <p className="card__desc">Nothing scheduled: every invoice is paid.</p>
          ) : (
            <div className="data-table">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Tenant</th>
                    <th>Invoice</th>
                  </tr>
                </thead>
                <tbody>
                  {calendar.map((invoice) => (
                    <tr key={invoice.id}>
                      <td className="nowrap">{formatNairobi(invoice.due_at)}</td>
                      <td>{invoice.tenant_name}</td>
                      <td className="mono">{invoice.id.slice(0, 8)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
