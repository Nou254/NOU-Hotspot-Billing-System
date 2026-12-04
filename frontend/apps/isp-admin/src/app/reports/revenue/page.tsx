/**
 * I22 — Revenue report
 * Route: /reports/revenue
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I22"
  title="Revenue report"
  endpoint="isp/report/revenue"
  description="Collected, outstanding and refunded amounts for the current period."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
