/**
 * invoice-detail — application-specific component.
 *
 * One platform invoice with its tenant, period and payment state.
 */

import { PaymentStatus } from "@nou/ui/src/components/payment-status";
import { formatKes, formatNairobi } from "@nou/ui/src/server/api";

export function InvoiceDetail({
  invoice,
}: {
  invoice: {
    id: string;
    tenant_name?: string;
    period: string;
    total_minor: number;
    amount_paid_minor: number;
    status: string;
    due_at?: string | null;
  };
}) {
  return (
    <section className="card">
      <h2 className="card__title">
        {invoice.period} · {invoice.tenant_name ?? invoice.id}
      </h2>
      <dl className="nou-detail-list">
        <div className="nou-detail-list__row"><dt>Total</dt><dd>{formatKes(invoice.total_minor)}</dd></div>
        <div className="nou-detail-list__row"><dt>Paid</dt><dd>{formatKes(invoice.amount_paid_minor)}</dd></div>
        <div className="nou-detail-list__row"><dt>Due</dt><dd>{formatNairobi(invoice.due_at)}</dd></div>
        <div className="nou-detail-list__row"><dt>Status</dt><dd><PaymentStatus status={invoice.status} /></dd></div>
      </dl>
    </section>
  );
}
