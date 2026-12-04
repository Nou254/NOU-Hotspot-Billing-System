/**
 * I36 — Refund settings
 * Route: /settings/refunds
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I36"
  title="Refund settings"
  endpoint="isp/settings"
  description="Tenant settings that govern refund approval and processing."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
