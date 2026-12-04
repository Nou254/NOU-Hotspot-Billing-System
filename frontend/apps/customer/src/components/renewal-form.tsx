/**
 * renewal-form — application-specific component.
 *
 * Package selection for renewal. Each option is a real radio input so keyboard
 * and screen-reader users get the same choices.
 */

"use client";

import { PlanCard } from "@nou/ui/src/components/plan-card";
import { formatKes } from "@nou/ui/src/server/api";

export function RenewalForm({
  packages,
  selected,
  onSelect,
  onSubmit,
  busy,
}: {
  packages: { id: string; name: string; price_minor: number; speed_down_kbps: number; billing_period_months: number }[];
  selected: string | null;
  onSelect: (id: string) => void;
  onSubmit: () => void;
  busy?: boolean;
}) {
  return (
    <div className="cp__panel">
      <div className="cp__form">
        {packages.map((pkg) => (
          <PlanCard
            key={pkg.id}
            name={pkg.name}
            price={formatKes(pkg.price_minor)}
            period={`${pkg.billing_period_months} month${pkg.billing_period_months === 1 ? "" : "s"} · ${pkg.speed_down_kbps / 1000} Mbps`}
            selected={selected === pkg.id}
            onSelect={() => onSelect(pkg.id)}
          />
        ))}
      </div>
      <button className="button button--primary" type="button" disabled={!selected || busy} onClick={onSubmit}>
        {busy ? "Starting payment…" : "Continue to payment"}
      </button>
    </div>
  );
}
