/**
 * refund-panel — application-specific component.
 *
 * Shows a refund request and the permitted next action. Approval and processing
 * are separate because processing is irreversible.
 */

import { PaymentStatus } from "@nou/ui/src/components/payment-status";

export function RefundPanel({
  refund,
  onApprove,
  onProcess,
}: {
  refund: { id: string; amount_minor: number; status: string; reason: string };
  onApprove?: () => void;
  onProcess?: () => void;
}) {
  return (
    <section className="card">
      <h2 className="card__title">Refund {refund.id.slice(0, 8)}</h2>
      <p className="card__desc">{refund.reason}</p>
      <p>
        <PaymentStatus status={refund.status} /> · KSh {(refund.amount_minor / 100).toLocaleString("en-KE")}
      </p>
      <div className="app-form__actions">
        {refund.status === "requested" && onApprove ? (
          <button className="btn btn--primary" type="button" onClick={onApprove}>Approve</button>
        ) : null}
        {refund.status === "approved" && onProcess ? (
          <button className="btn btn--danger" type="button" onClick={onProcess}>Process refund</button>
        ) : null}
      </div>
    </section>
  );
}
