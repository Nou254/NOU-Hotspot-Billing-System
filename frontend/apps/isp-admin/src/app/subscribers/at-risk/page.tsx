/**
 * I43 — At-risk queue
 * Route: /subscribers/at-risk
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I43"
  title="At-risk queue"
  endpoint="isp/at-risk"
  description="Subscribers in grace, suspended or approaching renewal. Reminders are explicit actions."
  emptyTitle="No at-risk subscribers"
  emptyDetail="Subscribers who need attention will appear here."
    />
  );
}
