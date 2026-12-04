/**
 * S14 — Global router fleet
 * Route: /infrastructure/routers
 * Application: superadmin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="S14"
  title="Global router fleet"
  endpoint="superadmin/infrastructure/routers"
  description="All routers across tenants with status and last heartbeat."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
