/** CP6 — Payment history
 *  Route: /payments
 *  Application: customer
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/18-the-customer-portal.md
 *
 *  Lists the subscriber's payments with status and reference, and opens the
 *  receipt detail for each. Renders the CP6a (empty history) state when
 *  there are no payments yet.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const payments = [
    {
      id: 'p1',
      method: 'M-Pesa',
      reference: 'Safaricom 80000 12345678',
      currency: 'KES',
      amount: '499',
      status: 'success',
      date: '2026-10-05 14:22 (EAT)',
      package: 'Premium 100Mbps',
    },
    {
      id: 'p2',
      method: 'Card',
      reference: 'tok_visa_9f3a',
      currency: 'KES',
      amount: '1499',
      status: 'success',
      date: '2026-11-03 09:05 (EAT)',
      package: 'Premium 500Mbps',
    },
  ];

  return (
    <main data-screen="CP6">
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
            {payments.map((p) => (
              <li key={p.id} className="cp__payment">
                <div className="cp__payment-head">
                  <span className="cp__payment-method">{p.method}</span>
                  <span className={`cp__payment-status cp__payment-status--${p.status}`}>
                    {p.status === 'success' ? 'Paid' : p.status}
                  </span>
                </div>
                <p className="cp__payment-reference">{p.reference}</p>
                <p className="cp__payment-amount">
                  {p.currency} {p.amount}
                </p>
                <p className="cp__payment-date">{p.date}</p>
                <p className="cp__payment-package">{p.package}</p>
                <a className="cp__payment-receipt" href={`/customer/payments/${p.id}`}>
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
