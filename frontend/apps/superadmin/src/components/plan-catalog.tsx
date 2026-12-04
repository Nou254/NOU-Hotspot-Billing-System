/**
 * plan-catalog — application-specific component.
 *
 * The platform plan cards with their pricing and limits.
 */

import { formatKes } from "@nou/ui/src/server/api";

export function PlanCatalog({
  plans,
}: {
  plans: { id: string; code: string; name: string; monthly_fee_minor: number; per_subscriber_fee_minor: number; included_subscribers: number; max_subscribers: number; is_active: boolean }[];
}) {
  return (
    <div className="dashboard-grid">
      {plans.map((plan) => (
        <article className="card" key={plan.id}>
          <h3 className="card__title">{plan.name}</h3>
          <p className="card__meta mono">{plan.code}</p>
          <p className="dashboard-card__value">{formatKes(plan.monthly_fee_minor)}<span className="card__meta"> / month</span></p>
          <p className="card__desc">
            {formatKes(plan.per_subscriber_fee_minor)} per subscriber after {plan.included_subscribers} included; maximum {plan.max_subscribers}.
          </p>
          <p className="card__meta">{plan.is_active ? "Active" : "Retired"}</p>
        </article>
      ))}
    </div>
  );
}
