/**
 * I12 — Voucher list
 * Route: /vouchers
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I12"
  title="Voucher list"
  endpoint="isp/vouchers"
  description="Voucher PINs issued by agents. Only hashes are stored after the batch is created."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
  detailBase="/vouchers"
  actions={(
    <a className="btn btn--primary" href="/vouchers/generate">Generate vouchers</a>
  )}
    />
  );
}
