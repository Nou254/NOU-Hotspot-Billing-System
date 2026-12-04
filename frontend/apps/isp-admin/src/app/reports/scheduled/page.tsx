/**
 * I26 — Scheduled reports
 * Route: /reports/scheduled
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I26"
  title="Scheduled reports"
  endpoint="isp/campaigns"
  description="Scheduled dispatches created from the report builder. Delivery runs through the campaign scheduler."
  emptyTitle="No scheduled reports"
  emptyDetail="Schedule a report to have it delivered automatically."
    />
  );
}
