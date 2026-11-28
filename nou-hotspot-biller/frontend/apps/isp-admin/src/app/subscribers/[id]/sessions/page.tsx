/** I6 — Router sessions
 *  Route: /routers/:id/sessions
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 */

export default async function Page({
  params,
  searchParams,
}: {
  params: { id: string };
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const { id } = await params;
  const sp = await searchParams;

  const sessions = [
    {
      subscriber: '+254 712 345 678',
      device: 'iPhone 15 Pro',
      ip: '10.0.0.123',
      lastSeen: '2026-11-04 10:12 (EAT)',
      status: 'active',
      bytesIn: '1.2 GB',
      bytesOut: '840 MB',
    },
    {
      subscriber: '+254 723 456 789',
      device: 'Pixel 8 Pro',
      ip: '10.0.0.142',
      lastSeen: '2026-11-03 18:40 (EAT)',
      status: 'offline',
      bytesIn: '890 MB',
      bytesOut: '310 MB',
    },
  ];

  return (
    <main data-screen="I6">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/routers">Routers</a>
          <span className="breadcrumb__sep">/</span>
          <a href={`/routers/${id}`}>Router {id}</a>
          <span className="breadcrumb__sep">/</span>
          <span>Sessions</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Sessions</p>
          <h1 className="app-shell__title">Active sessions</h1>
          <p className="app-shell__desc">
            The routers signed in to this tenant, and the subscribers that are
            using them.
          </p>
        </header>

        <div className="card">
          <div className="data-table">
            <table>
              <thead>
                <tr>
                  <th>Subscriber</th>
                  <th>Device</th>
                  <th>IP</th>
                  <th>Last seen</th>
                  <th>Status</th>
                  <th>Bytes</th>
                  <th className="nowrap">Actions</th>
                </tr>
              </thead>
              <tbody>
                {sessions.map((s) => (
                  <tr key={s.subscriber}>
                    <td>
                      <a className="data-table__link" href={`/subscribers`}>
                        {s.subscriber}
                      </a>
                    </td>
                    <td>{s.device}</td>
                    <td className="mono nowrap">{s.ip}</td>
                    <td className="nowrap">{s.lastSeen}</td>
                    <td>
                      <span className={`badge badge--${s.status === 'active' ? 'success' : 'neutral'}`}>
                        {s.status}
                      </span>
                    </td>
                    <td className="nowrap">
                      <span className="mono">
                        {s.bytesIn} in · {s.bytesOut} out
                      </span>
                    </td>
                    <td className="nowrap">
                      {s.status === 'active' ? (
                        <button className="btn btn--ghost btn--sm">
                          Disconnect
                        </button>
                      ) : (
                        <a className="btn btn--ghost btn--sm">
                          Re-sync
                        </a>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </main>
  );
}
