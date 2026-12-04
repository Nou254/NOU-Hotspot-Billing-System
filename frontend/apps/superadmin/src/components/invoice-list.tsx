/**
 * invoice-list — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function InvoiceList({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'period', label: 'Period' },
      { key: 'tenant_id', label: 'Tenant' },
      { key: 'total_minor', label: 'Total' },
      { key: 'status', label: 'Status' },
      ]}
      emptyTitle="No invoices"
      emptyDetail="Records appear here when they are available."
    />
  );
}
