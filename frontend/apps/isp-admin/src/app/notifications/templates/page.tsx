/** I27 — Notification templates
 *  Route: /notifications/templates
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 */

import { formatNairobi, serverApi } from "@nou/ui/src/server/api";

type TemplateVersion = {
  id: string;
  key: string;
  channel: string;
  version: number;
  subject: string | null;
  locale: string;
  updated_at: string;
};

export default async function Page() {
  const response = await serverApi<{ items: TemplateVersion[] }>("isp/templates");
  const rows = response?.items ?? [];

  // The endpoint returns every version; the list shows the newest one per key.
  const latest = new Map<string, TemplateVersion>();
  for (const row of rows) {
    const current = latest.get(row.key);
    if (!current || row.version > current.version) latest.set(row.key, row);
  }
  const templates = [...latest.values()].sort((a, b) => a.key.localeCompare(b.key));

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
          {templates.length === 0 ? (
            <div className="empty-state">
              <span className="empty-state__icon" aria-hidden="true">◎</span>
              <p className="empty-state__title">No templates yet</p>
              <p className="empty-state__detail">
                Seed the defaults, then edit the wording for this ISP.
              </p>
            </div>
          ) : (
            <div className="data-table">
              <table>
                <thead>
                  <tr>
                    <th>Template</th>
                    <th>Channel</th>
                    <th>Locale</th>
                    <th>Version</th>
                    <th>Updated</th>
                    <th className="nowrap">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {templates.map((template) => (
                    <tr key={template.id}>
                      <td>
                        <a
                          className="data-table__link"
                          href={`/notifications/templates/${template.key}`}
                        >
                          {template.key}
                        </a>
                      </td>
                      <td>{template.channel}</td>
                      <td>{template.locale}</td>
                      <td className="nowrap">v{template.version}</td>
                      <td className="nowrap">{formatNairobi(template.updated_at)}</td>
                      <td className="nowrap">
                        <a
                          className="btn btn--ghost btn--sm"
                          href={`/notifications/templates/${template.key}/edit`}
                        >
                          Edit
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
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
