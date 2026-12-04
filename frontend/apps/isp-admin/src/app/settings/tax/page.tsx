/**
 * I35 — Tax identity
 * Route: /settings/tax
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I35"
  title="Tax identity"
  endpoint="isp/settings"
  description="The legal name, tax number and invoice details used on receipts."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
