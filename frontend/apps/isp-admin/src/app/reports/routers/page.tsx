/**
 * I24 — Router performance
 * Route: /reports/routers
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I24"
  title="Router performance"
  endpoint="isp/routers"
  description="Router status, firmware and last heartbeat across the fleet."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
