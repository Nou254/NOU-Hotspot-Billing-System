/**
 * platform-invoices — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function PlatformInvoices({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'period', label: 'Period' },
      { key: 'total_minor', label: 'Total' },
      { key: 'amount_paid_minor', label: 'Paid' },
      { key: 'status', label: 'Status' },
      ]}
      emptyTitle="No platform invoices"
      emptyDetail="Records appear here when they are available."
    />
  );
}
