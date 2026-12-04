/** CP5 — Payment methods
 *  Route: /payment-methods
 *  Application: customer
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/18-the-customer-portal.md
 *
 *  Shows the stored payment methods and their status, with an add-card form
 *  and a "remove" control. Renders the CP5a / CP5b / CP5c state blocks when
 *  the account has no method, an active mandate, or a cancelled mandate.
 */

import { formatNairobi, serverApi } from "@nou/ui/src/server/api";
import { MandateControls } from "./mandate-controls";

type Mandate = {
  id: string;
  channel_id: string;
  channel_name: string | null;
  masked_account: string;
  status: string;
  created_at: string;
};

export default async function Page() {
  const methods = await serverApi<{ mandates: Mandate[] }>(
    "customer/payment-methods",
  );
  const mandates = methods?.mandates ?? [];

  return (
    <main data-screen="CP6">
      <div className="cp">
        {mandates.length === 0 ? (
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

        {mandates.some((m) => m.status === "active") ? (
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

        {mandates.some((m) => m.status === "cancelled") ? (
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
            {mandates.map((mandate) => (
              <li key={mandate.id} className="cp__method">
                <div className="cp__method-head">
                  <span className="cp__method-brand">
                    {mandate.channel_name ?? "Mobile money"}
                  </span>
                  <span
                    className={`cp__method-status cp__method-status--${mandate.status}`}
                  >
                    {mandate.status === "active" ? "Mandate" : "Cancelled"}
                  </span>
                </div>
                <p className="cp__method-detail">{mandate.masked_account}</p>
                <p className="cp__method-detail">
                  Added {formatNairobi(mandate.created_at)}
                </p>
                {mandate.status === "active" ? (
                  <MandateControls
                    mandateId={mandate.id}
                    label={`Cancel the mandate ending ${mandate.masked_account}`}
                  />
                ) : null}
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
