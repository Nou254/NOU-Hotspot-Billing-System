/** CP5 — Payment methods
 *  Route: /payment-methods
 *  Application: customer
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/18-the-customer-portal.md
 *
 *  Shows the stored payment methods and their status, with an add-card form
 *  and a "remove" control. Renders the CP5a / CP5b / CP5c state blocks when
 *  the account has no method, an active mandate, or a cancelled mandate.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const methods = [
    {
      id: 'm1',
      type: 'card',
      brand: 'Visa',
      last4: '4242',
      expiry: '12/28',
      status: 'active',
    },
    {
      id: 'm2',
      type: 'mobile',
      provider: 'M-Pesa',
      masked: '**** 4567',
      status: 'mandate',
    },
  ];

  return (
    <main data-screen="CP5">
      <div className="cp">
        {methods.length === 0 ? (
          // ── CP5a: no payment method ────────────────────────────────────
          <div className="cp__state cp__state--empty">
            <span aria-hidden="true">◎</span>
            <div>
              <strong>No payment method on file</strong>
              <p>
                Add a card or mobile payment method so you can pay for your
                subscription and renewals.
              </p>
            </div>
          </div>
        ) : null}

        {methods.some((m) => m.status === 'mandate') ? (
          // ── CP5b: mandate active ───────────────────────────────────────
          <div className="cp__state cp__state--mandate">
            <span aria-hidden="true">✓</span>
            <div>
              <strong>Auto-renewal mandate is active</strong>
              <p>
                Payments on this subscription will continue automatically. You
                can cancel the mandate at any time.
              </p>
            </div>
          </div>
        ) : null}

        {methods.some((m) => m.status === 'cancelled') ? (
          // ── CP5c: mandate cancelled ────────────────────────────────────
          <div className="cp__state cp__state--cancelled">
            <span aria-hidden="true">✘</span>
            <div>
              <strong>The auto-renewal mandate has been cancelled</strong>
              <p>This subscription will need to be renewed manually.</p>
            </div>
          </div>
        ) : null}

        <div className="cp__panel">
          <header className="cp__header">
            <p className="cp__kicker">Payment methods</p>
            <h1 className="cp__title">How you pay</h1>
          </header>

          <ul className="cp__method-list">
            {methods.map((m) => (
              <li key={m.id} className="cp__method">
                <div className="cp__method-head">
                  <span className="cp__method-brand">{m.brand ?? m.provider}</span>
                  <span className={`cp__method-status cp__method-status--${m.status}`}>
                    {m.status === 'mandate' ? 'Mandate' : 'Active'}
                  </span>
                </div>
                <p className="cp__method-detail">
                  {m.type === 'card'
                    ? `${m.brand?.charAt(0) ?? ''}••••${m.last4 ?? ''} · ${m.expiry ?? ''}`
                    : m.provider ?? ''}
                </p>
                {m.type === 'card' && (
                  <button
                    className="cp__method-remove"
                    aria-label={`Remove ${m.brand} ending ${m.last4}`}
                  >
                    Remove
                  </button>
                )}
              </li>
            ))}
          </ul>

          <div className="cp__actions">
            <a className="cp__link" href="/payments">
              My payment history
            </a>
            <a className="cp__link" href="/support">
              Need a different method?
            </a>
          </div>
        </div>
      </div>
    </main>
  );
}
