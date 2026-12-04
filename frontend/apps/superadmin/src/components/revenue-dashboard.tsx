/**
 * revenue-dashboard — application-specific component.
 *
 * Platform revenue summary and monthly trend.
 */

import { formatKes } from "@nou/ui/src/server/api";

export function RevenueDashboard({
  summary,
  trend,
}: {
  summary: Record<string, number>;
  trend: { month: string; collected_minor: number }[];
}) {
  return (
    <div className="app-shell__content">
      <section className="dashboard-grid">
        {Object.entries(summary).map(([key, value]) => (
          <article className="dashboard-card" key={key}>
            <p className="dashboard-card__label">{key.replaceAll("_", " ")}</p>
            <p className="dashboard-card__value">{key.includes("minor") ? formatKes(value) : value.toLocaleString("en-KE")}</p>
          </article>
        ))}
      </section>
      <section className="card">
        <h2 className="card__title">Monthly trend</h2>
        <table className="data-table">
          <thead><tr><th scope="col">Month</th><th scope="col">Collected</th></tr></thead>
          <tbody>
            {trend.map((row) => (
              <tr key={row.month}><td>{row.month}</td><td className="mono">{formatKes(row.collected_minor)}</td></tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
