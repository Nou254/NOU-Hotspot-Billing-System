/**
 * S21 — Filing report
 * Route: /filing/periods/:period
 * Application: superadmin
 *
 * Reads the live filing summary for one calendar month.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default async function Page({
  params,
}: {
  params: Promise<{ period: string }>;
}) {
  const { period } = await params;
  return (
    <main data-screen="S21">
      <div className="app-shell__content">
        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Filing</p>
          <h1 className="app-shell__title">Filing report · {period}</h1>
          <p className="app-shell__desc">
            Taxable platform revenue and the invoice rows behind the filing
            period. Export the CSV when the figures are reconciled.
          </p>
        </header>

        <div className="app-form__actions">
          <a
            className="btn btn--ghost"
            href={`/filing/periods/${period}/close`}
          >
            Close period
          </a>
          <a
            className="btn btn--primary"
            href={`/api/superadmin/filing/${period}/export`}
          >
            Export CSV
          </a>
        </div>

        <section className="card">
          <DataView
            screen="S21"
            title="Filing rows"
            endpoint={`superadmin/filing/${period}`}
            description="Invoices that make up this period."
            emptyTitle="Nothing filed in this period"
            emptyDetail="No platform invoices were issued in this month."
            embedded
          />
        </section>
      </div>
    </main>
  );
}
