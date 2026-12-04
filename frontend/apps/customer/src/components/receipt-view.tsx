/**
 * receipt-view — application-specific component.
 *
 * A printable receipt for one settled payment. The reference and amount are
 * repeated as text so a copy or screenshot remains meaningful.
 */

import { formatKes, formatNairobi } from "@nou/ui/src/server/api";

export type Receipt = {
  id: string;
  amount_minor: number;
  status: string;
  provider: string | null;
  provider_txn_id: string | null;
  verified_at: string | null;
  package_name?: string | null;
};

export function ReceiptView({ receipt }: { receipt: Receipt }) {
  return (
    <section className="cp__panel cp__panel--receipt">
      <header className="cp__header">
        <p className="cp__kicker">Receipt</p>
        <h2 className="cp__title">{formatKes(receipt.amount_minor)}</h2>
      </header>
      <dl className="cp__receipt">
        <div className="cp__receipt-row">
          <dt className="cp__receipt-label">Reference</dt>
          <dd className="cp__receipt-value mono">{receipt.provider_txn_id ?? receipt.id}</dd>
        </div>
        <div className="cp__receipt-row">
          <dt className="cp__receipt-label">Paid</dt>
          <dd className="cp__receipt-value">{formatNairobi(receipt.verified_at)}</dd>
        </div>
        <div className="cp__receipt-row">
          <dt className="cp__receipt-label">Method</dt>
          <dd className="cp__receipt-value">{receipt.provider ?? "Payment"}</dd>
        </div>
        {receipt.package_name ? (
          <div className="cp__receipt-row">
            <dt className="cp__receipt-label">Package</dt>
            <dd className="cp__receipt-value">{receipt.package_name}</dd>
          </div>
        ) : null}
        <div className="cp__receipt-row">
          <dt className="cp__receipt-label">Status</dt>
          <dd className="cp__receipt-value cp__receipt-value--success">{receipt.status}</dd>
        </div>
      </dl>
    </section>
  );
}
