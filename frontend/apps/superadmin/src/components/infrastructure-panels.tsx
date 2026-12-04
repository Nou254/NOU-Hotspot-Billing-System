/**
 * infrastructure-panels — application-specific component.
 *
 * Health panels for one infrastructure provider. Counts are shown as text and a
 * badge carries the tone, never the tone alone.
 */

import { Badge } from "@nou/ui/src/components/badge";

export function InfrastructurePanels({
  panels,
}: {
  panels: { key: string; title: string; status: string; detail: string }[];
}) {
  return (
    <div className="dashboard-grid">
      {panels.map((panel) => (
        <article className="dashboard-card" key={panel.key}>
          <p className="dashboard-card__label">{panel.title}</p>
          <p className="dashboard-card__value">
            <Badge variant={panel.status === "healthy" ? "success" : panel.status === "degraded" ? "warning" : "danger"}>
              {panel.status}
            </Badge>
          </p>
          <p className="dashboard-card__sub">{panel.detail}</p>
        </article>
      ))}
    </div>
  );
}
