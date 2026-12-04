/**
 * dashboard-grid — application-specific component.
 *
 * The four headline figures on the ISP dashboard. Each card links to the screen
 * that explains the number.
 */

export function DashboardGrid({
  metrics,
}: {
  metrics: { label: string; value: string | number; detail: string; href?: string }[];
}) {
  return (
    <div className="dashboard-grid">
      {metrics.map((metric) => (
        <article className="dashboard-card" key={metric.label}>
          <p className="dashboard-card__label">{metric.label}</p>
          <p className="dashboard-card__value">{metric.value}</p>
          <p className="dashboard-card__sub">
            {metric.href ? <a href={metric.href}>{metric.detail}</a> : metric.detail}
          </p>
        </article>
      ))}
    </div>
  );
}
