/**
 * S13 — Agent fleet
 * Route: /infrastructure/agents
 * Application: superadmin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="S13"
  title="Agent fleet"
  endpoint="superadmin/infrastructure/agents"
  description="Router agents and their last control-plane contact."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
