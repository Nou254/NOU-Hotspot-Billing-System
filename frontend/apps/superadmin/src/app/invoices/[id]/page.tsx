/**
 * S9 — Invoice detail
 * Route: /invoices/:id
 * Application: superadmin
 *
 * Shows one platform invoice, its line items and payment state.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <DataView
      screen="S9"
      title="Invoice detail"
      endpoint="superadmin/invoices"
      filterId={id}
      description="The invoice total, amount paid and the tenant it belongs to."
      emptyTitle="Invoice not found"
      emptyDetail="The invoice may have been voided."
      actions={<a className="btn btn--ghost" href="/invoices">Back to invoices</a>}
    />
  );
}
