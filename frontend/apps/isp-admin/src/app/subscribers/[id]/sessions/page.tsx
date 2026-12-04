/** Subscriber sessions
 *  Route: /subscribers/:id/sessions
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  The connection history for one line: when it came online, how much it
 *  carried, and whether the session is still open.
 */

import { formatNairobi, serverApi } from "@nou/ui/src/server/api";

type Session = {
  id: string;
  ip_address: string | null;
  started_at: string;
  ended_at: string | null;
  bytes_in: number;
  bytes_out: number;
};

function formatBytes(bytes: number): string {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const exponent = Math.min(
    units.length - 1,
    Math.floor(Math.log(bytes) / Math.log(1024)),
  );
  return `${(bytes / 1024 ** exponent).toFixed(exponent === 0 ? 0 : 1)} ${units[exponent]}`;
}

export default async function Page({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  const [subscriber, response] = await Promise.all([
    serverApi<{ msisdn: string }>(`isp/subscribers/${encodeURIComponent(id)}`),
    serverApi<{ items: Session[] }>(
      `isp/subscribers/${encodeURIComponent(id)}/sessions`,
    ),
  ]);
  const sessions = response?.items ?? [];

  return (
    <main data-screen="I6">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/subscribers">Subscribers</a>
          <span className="breadcrumb__sep">/</span>
          <a href={`/subscribers/${id}`}>{subscriber?.msisdn ?? id}</a>
          <span className="breadcrumb__sep">/</span>
          <span>Sessions</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Sessions</p>
          <h1 className="app-shell__title">Connection history</h1>
          <p className="app-shell__desc">
            Every session this line opened, newest first.
          </p>
        </header>

        <div className="card">
          {sessions.length === 0 ? (
            <div className="empty-state">
              <span className="empty-state__icon" aria-hidden="true">◎</span>
              <p className="empty-state__title">No sessions recorded</p>
              <p className="empty-state__detail">
                A session appears when the line signs in through a router.
              </p>
            </div>
          ) : (
            <div className="data-table">
              <table>
                <thead>
                  <tr>
                    <th>Started</th>
                    <th>Ended</th>
                    <th>IP</th>
                    <th>Status</th>
                    <th>Bytes</th>
                  </tr>
                </thead>
                <tbody>
                  {sessions.map((session) => (
                    <tr key={session.id}>
                      <td className="nowrap">{formatNairobi(session.started_at)}</td>
                      <td className="nowrap">
                        {session.ended_at ? formatNairobi(session.ended_at) : "—"}
                      </td>
                      <td className="mono nowrap">{session.ip_address ?? "—"}</td>
                      <td>
                        <span
                          className={`badge badge--${
                            session.ended_at ? "neutral" : "success"
                          }`}
                        >
                          {session.ended_at ? "closed" : "active"}
                        </span>
                      </td>
                      <td className="nowrap mono">
                        {formatBytes(session.bytes_in)} in ·{" "}
                        {formatBytes(session.bytes_out)} out
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
