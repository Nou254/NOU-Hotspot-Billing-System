/** I15 — Subscriber list
 *  Route: /subscribers
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  Lists the tenant’s subscribers with status, package, plan version, last
 *  activity and usage. Renders the I15a (no subscribers) empty state, and
 *  opens the I16a (in grace) and I16b (suspended) detail states when a
 *  subscriber’s subscription is not fully active.
 */

import { formatNairobi, serverApi } from "@nou/ui/src/server/api";

type Subscriber = {
  id: string;
  msisdn: string;
  name: string | null;
  status: string;
  state: string | null;
  package_name: string | null;
  package_version: number | null;
  data_cap_mb: number | null;
  bytes_this_month: number;
  last_seen_at: string | null;
};

function usagePercent(subscriber: Subscriber): number {
  if (!subscriber.data_cap_mb) return 0;
  const capBytes = subscriber.data_cap_mb * 1024 * 1024;
  if (capBytes <= 0) return 0;
  return Math.min(
    100,
    Math.round((subscriber.bytes_this_month / capBytes) * 100),
  );
}

function tone(state: string | null): string {
  if (state === "active") return "success";
  if (state === "grace" || state === "pending_payment") return "warning";
  return "danger";
}

export default async function Page() {
  const response = await serverApi<{ items: Subscriber[] }>(
    "isp/subscribers?limit=100",
  );
  const subscribers = response?.items ?? [];

  return (
    <main data-screen="I15">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Subscribers</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Directory</p>
          <h1 className="app-shell__title">Subscribers</h1>
          <p className="app-shell__desc">
            Search, filter and act on the ISP’s subscriber directory.
          </p>
        </header>

        {subscribers.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">◎</span>
            <p className="empty-state__title">No subscribers yet</p>
            <p className="empty-state__detail">
              Subscribers appear here after their first purchase in the captive
              portal.
            </p>
            <a className="empty-state__action btn btn--primary" href="/dashboard">
              Back to dashboard
            </a>
          </div>
        ) : (
          <div className="card">
            <div className="data-table">
              <thead>
                <tr>
                  <th>Phone</th>
                  <th>Plan</th>
                  <th>Version</th>
                  <th>Status</th>
                  <th>Last seen</th>
                  <th>Usage</th>
                  <th className="nowrap">Actions</th>
                </tr>
              </thead>
              <tbody>
                {subscribers.map((subscriber) => {
                  const status = subscriber.state ?? subscriber.status;
                  const usage = usagePercent(subscriber);
                  return (
                    <tr key={subscriber.id}>
                      <td>
                        <a
                          className="data-table__link"
                          href={`/subscribers/${subscriber.id}`}
                        >
                          {subscriber.msisdn}
                        </a>
                      </td>
                      <td className="nowrap">{subscriber.package_name ?? "—"}</td>
                      <td className="nowrap">
                        {subscriber.package_version
                          ? `v${subscriber.package_version}`
                          : "—"}
                      </td>
                      <td>
                        <span className={`badge badge--${tone(status)}`}>
                          {status}
                        </span>
                      </td>
                      <td className="nowrap">
                        {formatNairobi(subscriber.last_seen_at)}
                      </td>
                      <td className="nowrap">
                        <div className="progress-bar">
                          <div
                            className="progress-bar__fill"
                            style={{ width: `${usage}%` }}
                          />
                        </div>
                        <span className="mono">{usage}%</span>
                      </td>
                      <td className="nowrap">
                        <a
                          className="btn btn--ghost btn--sm"
                          href={`/subscribers/${subscriber.id}`}
                        >
                          Details
                        </a>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </div>
          </div>
        )}

        <div className="app-form__actions">
          <a className="btn btn--primary" href="/subscribers/new">
            + Add subscriber
          </a>
        </div>
      </div>
    </main>
  );
}
