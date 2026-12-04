/**
 * I41 — N.O.U. subscription
 * Route: /billing/subscription
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I41"
  title="N.O.U. subscription"
  endpoint="isp/platform/summary"
  description="The current platform plan, seat usage and amount due."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
