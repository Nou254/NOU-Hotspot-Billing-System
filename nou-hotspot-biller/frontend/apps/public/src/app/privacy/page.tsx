/**
 * P7 — Privacy policy
 * Route: /privacy
 * Application: public
 * Specification: docs/screens/screen-inventory.md (D02 register)
 *
 * The public privacy policy: what N.O.U. processes for tenants and their
 * subscribers, how long it is kept, and how to exercise the rights attached
 * to it.
 */
export default function Page() {
  return (
    <main data-screen="P7" id="main-content" className="site-main">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/">Home</a>
          <span className="breadcrumb__sep">/</span>
          <span>Privacy</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Legal</p>
          <h1 className="app-shell__title">Privacy policy</h1>
          <p className="app-shell__desc">
            How N.O.U. handles tenant, subscriber and payment data.
          </p>
        </header>

        <section className="card">
          <h2 className="card__title">Data we process</h2>
          <p className="card__desc">
            Subscriber phone numbers, package and session records, and the
            transaction references needed to reconcile mobile-money payments.
            Every record carries the tenant it belongs to, and tenants only
            ever see their own subscribers.
          </p>
        </section>

        <section className="card">
          <h2 className="card__title">How long we keep it</h2>
          <p className="card__desc">
            Transaction and invoice records are retained for the statutory
            accounting period. Session and device logs are kept for a rolling
            window that supports dispute resolution, then deleted.
          </p>
        </section>

        <section className="card">
          <h2 className="card__title">Your rights</h2>
          <p className="card__desc">
            Subscribers can ask their ISP for a copy of their records, a
            correction, or deletion of data that is no longer required for
            billing. Requests that affect statutory records are answered with
            the reason they cannot be fulfilled.
          </p>
        </section>

        <section className="card">
          <h2 className="card__title">Contact</h2>
          <p className="card__desc">
            Privacy questions go to the ISP that serves your connection. For
            platform-level questions, contact N.O.U. support through the
            console.
          </p>
        </section>
      </div>
    </main>
  );
}
