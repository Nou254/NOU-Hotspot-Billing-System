/** I16 — Subscriber detail
 *  Route: /subscribers/:id
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  The subscriber’s operational detail: overview, devices, transactions,
 *  notification and role history. Renders the I1b (provisioning_blocked)
 *  banner when the tenant is blocked, and opens the I16a / I16b states
 *  flagged in the list.
 */

import { formatKes, formatNairobi, serverApi } from "@nou/ui/src/server/api";

type SubscriberDetail = {
  id: string;
  msisdn: string;
  name: string | null;
  email: string | null;
  status: string;
  state: string | null;
  package_name: string | null;
  price_minor: number | null;
  current_period_start: string | null;
  current_period_end: string | null;
  grace_ends_at: string | null;
};

type Transaction = {
  id: string;
  amount_minor: number;
  status: string;
  provider_txn_id: string | null;
  verified_at: string | null;
  initiated_at: string | null;
  package_name: string | null;
};

type Session = {
  id: string;
  ip_address: string | null;
  started_at: string;
  ended_at: string | null;
};

const TABS = [
  { id: "overview", label: "Overview" },
  { id: "devices", label: "Devices & sessions" },
  { id: "transactions", label: "Transactions" },
  { id: "notifications", label: "Notifications" },
  { id: "roles", label: "Roles" },
];

export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { id } = await params;
  const sp = await searchParams;
  const enforcement = (sp.enforcement as string) ?? "current";

  const subscriber = await serverApi<SubscriberDetail>(
    `isp/subscribers/${encodeURIComponent(id)}`,
  );

  if (!subscriber) {
    return (
      <main data-screen="I4">
        <div className="app-shell__content">
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">◎</span>
            <p className="empty-state__title">Subscriber not found</p>
            <p className="empty-state__detail">
              The subscriber may have been removed, or the link is stale.
            </p>
            <a className="empty-state__action btn btn--primary" href="/subscribers">
              Back to subscribers
            </a>
          </div>
        </div>
      </main>
    );
  }

  const [transactions, sessions] = await Promise.all([
    serverApi<{ items: Transaction[] }>(
      `isp/transactions?msisdn=${encodeURIComponent(subscriber.msisdn)}&limit=5`,
    ),
    serverApi<{ items: Session[] }>(
      `isp/subscribers/${encodeURIComponent(id)}/sessions`,
    ),
  ]);
  const payments = transactions?.items ?? [];
  const activeSessions = (sessions?.items ?? []).filter(
    (session) => session.ended_at === null,
  );

  const status = subscriber.state ?? subscriber.status;
  const active = status === "active";

  return (
    <main data-screen="I4" data-subscriber-state={active ? "active" : status}>
      {enforcement === "provisioning_blocked" ? (
        <div className="enforcement-banner enforcement-banner--provisioning">
          <span className="enforcement-banner__icon" aria-hidden="true">!</span>
          <h2 className="enforcement-banner__title">Provisioning blocked</h2>
          <p className="enforcement-banner__detail">
            The tenant is serving subscriptions from another provider. New
            actions on this subscriber are disabled until it is resolved.
          </p>
          <div className="enforcement-banner__actions">
            <a className="btn btn--primary" href="/settings/enforcement">
              View enforcement
            </a>
          </div>
        </div>
      ) : null}

      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/subscribers">Subscribers</a>
          <span className="breadcrumb__sep">/</span>
          <a href={`/subscribers/${id}`}>{subscriber.msisdn}</a>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">{status}</p>
          <h1 className="app-shell__title">{subscriber.msisdn}</h1>
          <p className="app-shell__desc">{subscriber.name ?? "Unnamed subscriber"}</p>
        </header>

        <div className="card">
          <dl className="data-table">
            <div>
              <dt>Name</dt>
              <dd>{subscriber.name ?? "—"}</dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>{subscriber.email ?? "—"}</dd>
            </div>
            <div>
              <dt>Status</dt>
              <dd>
                <span
                  className={`badge badge--${
                    active ? "success" : status === "grace" ? "warning" : "danger"
                  }`}
                >
                  {status}
                </span>
              </dd>
            </div>
            <div>
              <dt>Plan</dt>
              <dd>
                {subscriber.package_name ?? "—"}{" "}
                <span className="mono">
                  {subscriber.price_minor !== null
                    ? formatKes(subscriber.price_minor)
                    : ""}
                </span>
              </dd>
            </div>
            <div>
              <dt>Started</dt>
              <dd>{formatNairobi(subscriber.current_period_start)}</dd>
            </div>
            <div>
              <dt>Expires</dt>
              <dd>{formatNairobi(subscriber.current_period_end)}</dd>
            </div>
            <div>
              <dt>Grace ends</dt>
              <dd>{formatNairobi(subscriber.grace_ends_at)}</dd>
            </div>
          </dl>
        </div>

        <div className="app-form__actions">
          <div className="btn-group">
            {TABS.map((tab) => (
              <a key={tab.id} className="btn btn--ghost btn--sm" href={`#${tab.id}`}>
                {tab.label}
              </a>
            ))}
          </div>
        </div>

        <section id="overview" className="card">
          <h3 className="card__title">Overview</h3>
          <p className="card__desc">
            {active
              ? `Active subscription, renewing on ${formatNairobi(
                  subscriber.current_period_end,
                )}.`
              : `Subscription is ${status}; the line is not serving traffic.`}
          </p>
        </section>

        <section id="devices" className="card">
          <h3 className="card__title">Devices &amp; sessions</h3>
          <p className="card__desc">
            {active
              ? `${activeSessions.length} session${
                  activeSessions.length === 1 ? "" : "s"
                } currently online.`
              : "Sessions are not available while the subscription is not active."}
          </p>
          {activeSessions.length > 0 ? (
            <div className="data-table">
              <table>
                <thead>
                  <tr>
                    <th>IP address</th>
                    <th>Started</th>
                  </tr>
                </thead>
                <tbody>
                  {activeSessions.map((session) => (
                    <tr key={session.id}>
                      <td className="mono">{session.ip_address ?? "—"}</td>
                      <td className="nowrap">{formatNairobi(session.started_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
        </section>

        <section id="transactions" className="card">
          <h3 className="card__title">Transactions (last 5)</h3>
          <p className="card__desc">
            {payments.length === 0
              ? "No payments recorded for this line yet."
              : "Purchase and renewal activity for this line."}
          </p>
          {payments.length > 0 ? (
            <div className="data-table">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Reference</th>
                    <th>Amount</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {payments.map((payment) => (
                    <tr key={payment.id}>
                      <td>{formatNairobi(payment.verified_at ?? payment.initiated_at)}</td>
                      <td className="mono">
                        {payment.provider_txn_id ?? payment.id.slice(0, 8)}
                      </td>
                      <td className="nowrap">{formatKes(payment.amount_minor)}</td>
                      <td>
                        <span
                          className={`badge badge--${
                            payment.status === "succeeded" ? "success" : "warning"
                          }`}
                        >
                          {payment.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
        </section>

        <section id="notifications" className="card">
          <h3 className="card__title">Notifications</h3>
          <p className="card__desc">
            Delivery history is sent from this line’s own portal
            (<a className="data-table__link" href="/notifications">notifications</a>);
            the platform keeps the provider receipts with the delivery.
          </p>
        </section>
      </div>
    </main>
  );
}
