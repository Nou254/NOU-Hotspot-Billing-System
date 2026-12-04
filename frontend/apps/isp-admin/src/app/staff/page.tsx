/**
 * I31 — Staff
 * Route: /staff
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I31"
  title="Staff"
  endpoint="isp/staff"
  description="Owners, admins and staff who can sign in to this workspace."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
  actions={(
    <a className="btn btn--primary" href="/staff/invite">Invite staff</a>
  )}
    />
  );
}
