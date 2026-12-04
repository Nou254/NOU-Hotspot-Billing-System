/**
 * subscription-card — application-specific component.
 *
 * The at-a-glance subscription summary used on the dashboard and account page.
 */

import { formatKes, formatNairobi } from "@nou/ui/src/server/api";

export function SubscriptionCard({
  subscription,
}: {
  subscription: {
    package_name: string;
    state: string;
    price_minor: number;
    period_end: string;
    speed_down_kbps: number;
    data_cap_mb: number | null;
  };
}) {
  return (
    <section className="cp__panel">
      <h2 className="cp__title">{subscription.package_name}</h2>
      <dl className="cp__summary">
        <p><dt className="cp__summary-label">Status</dt><dd className="cp__summary-value">{subscription.state}</dd></p>
        <p><dt className="cp__summary-label">Price</dt><dd className="cp__summary-value">{formatKes(subscription.price_minor)}</dd></p>
        <p><dt className="cp__summary-label">Renews</dt><dd className="cp__summary-value">{formatNairobi(subscription.period_end)}</dd></p>
        <p><dt className="cp__summary-label">Speed</dt><dd className="cp__summary-value">{subscription.speed_down_kbps / 1000} Mbps</dd></p>
        <p><dt className="cp__summary-label">Data</dt><dd className="cp__summary-value">{subscription.data_cap_mb ? `${subscription.data_cap_mb / 1000} GB` : "Unlimited"}</dd></p>
      </dl>
    </section>
  );
}
