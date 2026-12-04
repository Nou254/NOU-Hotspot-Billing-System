/**
 * I14 — Voucher detail
 * Route: /vouchers/:id
 * Application: isp-admin
 *
 * Shows one voucher from the tenant's issued inventory.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <DataView
      screen="I14"
      title="Voucher detail"
      endpoint="isp/vouchers"
      filterId={id}
      description="The voucher's package, value, redemption state and expiry."
      emptyTitle="Voucher not found"
      emptyDetail="The voucher may belong to another tenant."
      actions={<a className="btn btn--ghost" href="/vouchers">Back to vouchers</a>}
      hidden={["pin_hash"]}
    />
  );
}
