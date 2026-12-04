/**
 * S12 — RADIUS cluster
 * Route: /infrastructure/radius
 * Application: superadmin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="S12"
  title="RADIUS cluster"
  endpoint="superadmin/infrastructure/radius"
  description="RADIUS nodes, health and the accounting backlog."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
