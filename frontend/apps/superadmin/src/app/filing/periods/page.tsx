/**
 * S20 — Filing periods
 * Route: /filing/periods
 * Application: superadmin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="S20"
  title="Filing periods"
  endpoint="superadmin/filing/outstanding"
  description="Outstanding platform invoices grouped by tenant for the current filing period."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
