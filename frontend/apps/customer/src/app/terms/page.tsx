/**
 * CP12 — Terms and privacy
 * Route: /terms
 * Application: customer
 *
 * The customer-facing summary of the terms of service and the data the
 * platform processes. It is written for subscribers, not lawyers.
 */

export default function Page() {
  return (
    <main data-screen="CP12">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">Legal</p>
          <h1 className="cp__title">Terms and privacy</h1>
        </header>

        <section className="cp__panel">
          <h2 className="cp__title">Using the service</h2>
          <p>
            Your subscription is provided by your internet service provider
            (ISP). N.O.U. Hotspot Biller operates the billing and access
            platform on the ISP&apos;s behalf.
          </p>
          <ul className="cp__issue-list">
            <li>Keep your phone and one-time codes private.</li>
            <li>A subscription covers the devices allowed by your package.</li>
            <li>Service may pause when a payment is overdue.</li>
            <li>Contact your ISP for changes to coverage or equipment.</li>
          </ul>
        </section>

        <section className="cp__panel">
          <h2 className="cp__title">Payments</h2>
          <p>
            Payments are collected by your ISP through its payment channels.
            N.O.U. does not hold subscriber funds. A receipt is available under
            Payments after the provider confirms the transaction.
          </p>
        </section>

        <section className="cp__panel">
          <h2 className="cp__title">Privacy</h2>
          <p>
            We process your phone number, subscription state, device identifiers
            and payment references to provide connectivity and support. We do
            not sell personal data. Records are retained only as long as needed
            for billing, fraud prevention and legal obligations.
          </p>
          <p>
            You can ask your ISP for a copy of your data or raise a privacy
            concern through the support page.
          </p>
        </section>

        <div className="cp__actions">
          <a className="cp__link" href="/support">Contact support</a>
          <a className="cp__link" href="/dashboard">Back to dashboard</a>
        </div>
      </div>
    </main>
  );
}
