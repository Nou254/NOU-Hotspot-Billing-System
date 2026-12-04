/**
 * I21 — Refund administration
 * Route: /refunds
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I21"
  title="Refund administration"
  endpoint="isp/refunds"
  description="Refund requests against settled payments. Approval and processing are separate, audited steps."
  emptyTitle="No refund requests"
  emptyDetail="Refund requests raised by support staff appear here."
    />
  );
}
