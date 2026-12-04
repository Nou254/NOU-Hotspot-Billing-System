/** CP16 — Receipt detail
 *  Route: /payments/:paymentId
 *  Application: customer
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/18-the-customer-portal.md
 *
 *  Shows the full receipt: method, reference, amount, currency, date and the
 *  package paid for, with the CP16a (not found / no access) state when the
 *  payment doesn’t belong to this account.
 */ export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ paymentId: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { paymentId } = await params;
  const sp = await searchParams;

  const payment = {
    id: 'p1',
    method: 'M-Pesa',
    reference: 'Safaricom 80000 12345678',
    currency: 'KES',
    amount: '499',
    date: '2026-10-05 14:22 (EAT)',
    package: 'Premium 100Mbps',
    status: 'success',
    description: 'Monthly subscription — Premium 100Mbps',
  };

  return (
    <main data-screen="CP15">
      {payment.id !== paymentId ? (
        // ── CP16a: not found / no access ────────────────────────────────
        <div className="cp__state cp__state--empty">
          <span aria-hidden="true">◎</span>
          <div>
            <strong>No receipt found</strong>
            <p>
              This receipt doesn’t belong to your account. It may have been
              deleted, or you may be trying to open it from another account.
            </p>
          </div>
        </div>
      ) : (
        <div className="cp__panel cp__panel--receipt">
          <header className="cp__header">
            <p className="cp__kicker">Receipt</p>
            <h1 className="cp__title">Receipt</h1>
          </header>

          <div className="cp__receipt">
            <p className="cp__receipt-id">Invoice {payment.id}</p>

            <div className="cp__receipt-row">
              <span className="cp__receipt-label">Method</span>
              <span className="cp__receipt-value">{payment.method}</span>
            </div>
            <div className="cp__receipt-row">
              <span className="cp__receipt-label">Reference</span>
              <span className="cp__receipt-value">{payment.reference}</span>
            </div>
            <div className="cp__receipt-row">
              <span className="cp__receipt-label">Amount</span>
              <span className="cp__receipt-value">
                {payment.currency} {payment.amount}
              </span>
            </div>
            <div className="cp__receipt-row">
              <span className="cp__receipt-label">Date</span>
              <span className="cp__receipt-value">{payment.date}</span>
            </div>
            <div className="cp__receipt-row">
              <span className="cp__receipt-label">Package</span>
              <span className="cp__receipt-value">{payment.package}</span>
            </div>
            <div className="cp__receipt-row">
              <span className="cp__receipt-label">Status</span>
              <span className={`cp__receipt-value cp__receipt-value--${payment.status}`}>
                {payment.status}
              </span>
            </div>
            <div className="cp__receipt-row">
              <span className="cp__receipt-label">Description</span>
              <span className="cp__receipt-value">{payment.description}</span>
            </div>
          </div>

          <div className="cp__actions">
            <a className="cp__link" href="/payments">
              Back to payment history
            </a>
          </div>
        </div>
      )}
    </main>
  );
}
