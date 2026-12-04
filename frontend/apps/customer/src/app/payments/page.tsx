/** CP6 — Payment history
 *  Route: /payments
 *  Application: customer
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/18-the-customer-portal.md
 *
 *  Lists the subscriber's payments with status and reference, and opens the
 *  receipt detail for each. Renders the CP6a (empty history) state when
 *  there are no payments yet.
 */

import { formatKes, formatNairobi, serverApi } from "@nou/ui/src/server/api";

type Payment = {
  id: string;
  amount_minor: number;
  status: string;
  provider: string | null;
  provider_txn_id: string | null;
  initiated_at: string | null;
  verified_at: string | null;
};

const STATUS_LABEL: Record<string, string> = {
  succeeded: "Paid",
  pending: "Pending",
  failed: "Failed",
  expired: "Expired",
};

const STATUS_TONE: Record<string, string> = {
  succeeded: "success",
  pending: "pending",
  failed: "failed",
  expired: "expired",
};

export default async function Page() {
  const history = await serverApi<{ items: Payment[] }>("customer/payments");
  const payments = history?.items ?? [];

  return (
    <main data-screen="CP5">
      <div className="cp">
        {payments.length === 0 ? (
          // ── CP6a: empty history ────────────────────────────────────────
          <div className="cp__state cp__state--empty">
            <span aria-hidden="true">⊘</span>
            <div>
              <strong>No payment history yet</strong>
              <p>
                When you pay for your subscription or a renewal, your payments
                will appear here with their receipts.
              </p>
            </div>
          </div>
        ) : null}

        <div className="cp__panel">
          <header className="cp__header">
            <p className="cp__kicker">Payments</p>
            <h1 className="cp__title">Payment history</h1>
          </header>

          <ul className="cp__payments-list">
            {payments.map((payment) => (
              <li key={payment.id} className="cp__payment">
                <div className="cp__payment-head">
                  <span className="cp__payment-method">
                    {payment.provider ?? "Payment"}
                  </span>
                  <span
                    className={`cp__payment-status cp__payment-status--${
                      STATUS_TONE[payment.status] ?? "pending"
                    }`}
                  >
                    {STATUS_LABEL[payment.status] ?? payment.status}
                  </span>
                </div>
                <p className="cp__payment-reference">
                  {payment.provider_txn_id ?? payment.id}
                </p>
                <p className="cp__payment-amount">
                  {formatKes(payment.amount_minor)}
                </p>
                <p className="cp__payment-date">
                  {formatNairobi(payment.verified_at ?? payment.initiated_at)}
                </p>
                <a
                  className="cp__payment-receipt"
                  href={`/payments/${payment.id}`}
                >
                  View receipt
                </a>
              </li>
            ))}
          </ul>

          <div className="cp__actions">
            <a className="cp__link" href="/renew">
              Renew now
            </a>
          </div>
        </div>
      </div>
    </main>
  );
}
