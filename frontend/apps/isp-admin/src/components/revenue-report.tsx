/**
 * revenue-report — application-specific component.
 *
 * Summarises revenue by status. The page supplies the API summary; this
 * component does no arithmetic beyond formatting minor units.
 */

import { formatKes } from "@nou/ui/src/server/api";

export function RevenueReport({
  summary,
}: {
  summary: Record<string, number>;
}) {
  return (
    <div className="dashboard-grid">
      {Object.entries(summary).map(([key, value]) => (
        <article className="dashboard-card" key={key}>
          <p className="dashboard-card__label">{key.replaceAll("_", " ")}</p>
          <p className="dashboard-card__value">
            {key.includes("minor") ? formatKes(value) : value.toLocaleString("en-KE")}
          </p>
        </article>
      ))}
    </div>
  );
}
