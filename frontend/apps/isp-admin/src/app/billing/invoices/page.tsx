/**
 * I39 — Platform invoices
 * Route: /billing/invoices
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I39"
  title="Platform invoices"
  endpoint="isp/platform/invoices"
  description="Invoices N.O.U. issues to this ISP for the platform subscription."
  emptyTitle="No platform invoices"
  emptyDetail="Invoices appear after the first billing period closes."
    />
  );
}
