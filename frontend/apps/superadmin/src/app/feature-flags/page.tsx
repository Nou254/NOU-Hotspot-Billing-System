/**
 * S17 — Feature flags
 * Route: /feature-flags
 * Application: superadmin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="S17"
  title="Feature flags"
  endpoint="superadmin/feature-flags"
  description="Deterministic rollouts. A tenant sees a flag when it is globally enabled, listed or inside the rollout percentage."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
