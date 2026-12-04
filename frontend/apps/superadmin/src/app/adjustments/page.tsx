/**
 * S24 — Adjustments
 * Route: /adjustments
 * Application: superadmin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="S24"
  title="Adjustments"
  endpoint="superadmin/adjustments"
  description="Credits and write-offs applied to platform invoices, each attributed to the staff member."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
