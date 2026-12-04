/**
 * I42 — Staff audit log
 * Route: /staff/audit
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I42"
  title="Staff audit log"
  endpoint="isp/audit"
  description="Every privileged staff action, newest first."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
