/**
 * filing-report — application-specific component.
 *
 * The filing totals for a period and the invoice rows behind them.
 */

import { RecordList } from "@nou/ui/src/components/record-list";
import { formatKes } from "@nou/ui/src/server/api";

export function FilingReport({
  summary,
  rows,
}: {
  summary: Record<string, number>;
  rows: Record<string, unknown>[];
}) {
  return (
    <div className="app-shell__content">
      <section className="dashboard-grid">
        {Object.entries(summary).map(([key, value]) => (
          <article className="dashboard-card" key={key}>
            <p className="dashboard-card__label">{key.replaceAll("_", " ")}</p>
            <p className="dashboard-card__value">{key.includes("minor") ? formatKes(value) : value.toLocaleString("en-KE")}</p>
          </article>
        ))}
      </section>
      <RecordList
        rows={rows}
        columns={[
          { key: "tenant_name", label: "Tenant" },
          { key: "invoice_number", label: "Invoice" },
          { key: "total_minor", label: "Total" },
          { key: "status", label: "Status" },
        ]}
        emptyTitle="No invoices in this period"
        emptyDetail="No platform invoices were issued in the selected month."
      />
    </div>
  );
}
