/**
 * I19 — Transactions
 * Route: /transactions
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I19"
  title="Transactions"
  endpoint="isp/transactions"
  description="Payments initiated by subscribers, with provider references and verification state."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
  detailBase="/transactions"
    />
  );
}
