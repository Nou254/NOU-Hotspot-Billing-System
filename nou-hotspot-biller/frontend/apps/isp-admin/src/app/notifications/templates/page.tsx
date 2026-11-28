/** I27 — Notification templates
 *  Route: /notifications/templates
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 */

export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const templates = [
    {
      id: 'tpl-renewal-grace',
      name: 'Grace reminder',
      category: 'dunning',
      status: 'active' as const,
      version: 3,
      sentThisMonth: 1240,
    },
    {
      id: 'tpl-expiry',
      name: 'Expiry expiry',
      category: 'dunning',
      status: 'active' as const,
      version: 2,
      sentThisMonth: 96,
    },
    {
      id: 'tpl-at-risk',
      name: 'At-risk outreach',
      category: 'dunning',
      status: 'draft' as const,
      version: 1,
      sentThisMonth: 0,
    },
  ];

  return (
    <main data-screen="I27">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Notification templates</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Notifications</p>
          <h1 className="app-shell__title">Notification templates</h1>
          <p className="app-shell__desc">
            The message templates the platform sends for renewals, dunning,
            grace and suspension. Each is classified and versioned.
          </p>
        </header>

        <div className="card">
          <div className="data-table">
            <table>
              <thead>
                <tr>
                  <th>Template</th>
                  <th>Category</th>
                  <th>Status</th>
                  <th>Version</th>
                  <th>Sent this month</th>
                  <th className="nowrap">Actions</th>
                </tr>
              </thead>
              <tbody>
                {templates.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <a className="data-table__link" href={`/notifications/templates/${t.id}`}>
                        {t.name}
                      </a>
                    </td>
                    <td>{t.category}</td>
                    <td>
                      <span className={`badge badge--${t.status === 'active' ? 'success' : 'neutral'}`}>
                        {t.status}
                      </span>
                    </td>
                    <td className="nowrap">{t.version}</td>
                    <td className="nowrap">{t.sentThisMonth}</td>
                    <td className="nowrap">
                      <a className="btn btn--ghost btn--sm" href={`/notifications/templates/${t.id}/edit`}>
                        Edit
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="app-form__actions">
          <a className="btn btn--primary" href="/notifications/templates/new">
            + New template
          </a>
        </div>
      </div>
    </main>
  );
}
