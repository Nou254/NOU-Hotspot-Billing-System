/**
 * I8 — Zones and walled garden
 * Route: /zones
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I8"
  title="Zones and walled garden"
  endpoint="isp/zones"
  description="Coverage zones and the sites that group routers for reporting."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
