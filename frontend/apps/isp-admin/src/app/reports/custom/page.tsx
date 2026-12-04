/**
 * I25 — Custom report builder
 * Route: /reports/custom
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I25"
  title="Custom report builder"
  endpoint="isp/report/revenue"
  description="The revenue ledger used as the basis for custom exports."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
