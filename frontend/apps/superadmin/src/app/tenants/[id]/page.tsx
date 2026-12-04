/** S3 — Tenant detail
 *  Route: /tenants/:id
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The tenant’s detail: billing identity, contact, status, subscriber
 *  count, enforcement status and the shutdown window. Renders the S3 (past
 *  its shutdown) state when the deadline has passed.
 */

import { Icon } from "@nou/ui/src/components/icon";
import { formatKes, formatNairobi, serverApi } from "@nou/ui/src/server/api";

type TenantDetail = {
  id: string;
  subdomain: string;
  name: string;
  status: string;
  contact_email: string;
  contact_phone: string;
  plan_name: string | null;
  suspended_at: string | null;
  created_at: string;
  subscriptions: Record<string, number>;
  revenue_30d_minor: number;
};

type Invoice = {
  id: string;
  tenant_name: string;
  invoice_number: string;
  status: string;
  total_minor: number;
  amount_paid_minor: number;
  period_end: string;
  due_at: string;
};

export default async function Page({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  const [tenant, invoiceResponse] = await Promise.all([
    serverApi<TenantDetail>(`superadmin/tenants/${encodeURIComponent(id)}`),
    serverApi<{ items: Invoice[] }>("superadmin/invoices"),
  ]);

  if (!tenant) {
    return (
      <main data-screen="S3">
        <div className="app-shell__content">
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">
              <Icon name="warning" />
            </span>
            <p className="empty-state__title">Tenant not found</p>
            <p className="empty-state__detail">
              The tenant may have been removed, or the link is stale.
            </p>
            <a className="empty-state__action btn btn--ghost" href="/tenants">
              Back to tenants
            </a>
          </div>
        </div>
      </main>
    );
  }

  const invoices = (invoiceResponse?.items ?? []).filter(
    (invoice) => invoice.tenant_name === tenant.name,
  );
  const latestInvoice = invoices[0];
  const pendingInvoices = invoices.filter(
    (invoice) => invoice.status !== "paid" && invoice.status !== "void",
  );

  const subscriptions = tenant.subscriptions ?? {};
  const activeSubscriptions = subscriptions.active ?? 0;
  const totalSubscriptions = Object.values(subscriptions).reduce(
    (total, count) => total + count,
    0,
  );

  const blocks = [
    { label: "Subscriptions", value: totalSubscriptions.toString() },
    { label: "Active", value: activeSubscriptions.toString() },
    { label: "Revenue (30 days)", value: formatKes(tenant.revenue_30d_minor) },
    { label: "Pending invoices", value: pendingInvoices.length.toString() },
    { label: "Enforcement", value: tenant.status.replace(/_/g, " ") },
  ];

  return (
    <main data-screen="S3">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/tenants">Tenants</a>
          <span className="breadcrumb__sep">/</span>
          <a href={`/tenants/${id}`}>{tenant.name}</a>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">{tenant.status.replace(/_/g, " ")}</p>
          <h1 className="app-shell__title">{tenant.name}</h1>
          <p className="app-shell__desc">
            {tenant.contact_email} · {tenant.contact_phone}
          </p>
        </header>

        <div className="card">
          <dl className="data-table">
            <div>
              <dt>Status</dt>
              <dd>
                <span
                  className={`badge badge--${
                    tenant.status === "active" ? "success" : "danger"
                  }`}
                >
                  {tenant.status.replace(/_/g, " ")}
                </span>
              </dd>
            </div>
            <div>
              <dt>Subdomain</dt>
              <dd className="mono">{tenant.subdomain}</dd>
            </div>
            <div>
              <dt>Plan</dt>
              <dd>{tenant.plan_name ?? "—"}</dd>
            </div>
            <div>
              <dt>Onboarded</dt>
              <dd>{formatNairobi(tenant.created_at)}</dd>
            </div>
            <div>
              <dt>Last invoice</dt>
              <dd className="mono">{latestInvoice?.invoice_number ?? "—"}</dd>
            </div>
            <div>
              <dt>Period end</dt>
              <dd>{formatNairobi(latestInvoice?.period_end)}</dd>
            </div>
            <div>
              <dt>Suspended at</dt>
              <dd>{formatNairobi(tenant.suspended_at)}</dd>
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
                {blocks.map((block) => (
                  <tr key={block.label}>
                    <td>{block.label}</td>
                    <td className="nowrap">{block.value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="card">
          <h3 className="card__title">Invoices</h3>
          {invoices.length === 0 ? (
            <p className="card__desc">No platform invoices issued yet.</p>
          ) : (
            <div className="data-table">
              <table>
                <thead>
                  <tr>
                    <th>Invoice</th>
                    <th>Status</th>
                    <th>Total</th>
                    <th>Due</th>
                  </tr>
                </thead>
                <tbody>
                  {invoices.map((invoice) => (
                    <tr key={invoice.id}>
                      <td className="mono">{invoice.invoice_number}</td>
                      <td>{invoice.status.replace(/_/g, " ")}</td>
                      <td className="nowrap">{formatKes(invoice.total_minor)}</td>
                      <td className="nowrap">{formatNairobi(invoice.due_at)}</td>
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
