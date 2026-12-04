/**
 * I20 — Transaction detail
 * Route: /transactions/:id
 * Application: isp-admin
 *
 * Shows one payment with its provider evidence and verification timestamps.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <DataView
      screen="I20"
      title="Transaction detail"
      endpoint={`isp/transactions/${id}`}
      description="Provider reference, amount and verification evidence for this payment."
      emptyTitle="Transaction not found"
      emptyDetail="The transaction may belong to another tenant."
      actions={<a className="btn btn--ghost" href="/transactions">Back to transactions</a>}
    />
  );
}
