/**
 * I28 — Campaigns
 * Route: /notifications/campaigns
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I28"
  title="Campaigns"
  endpoint="isp/campaigns"
  description="Bulk SMS campaigns and their delivery state. A campaign sends only when dispatched."
  emptyTitle="No campaigns yet"
  emptyDetail="Create a campaign to message a subscriber segment."
    />
  );
}
