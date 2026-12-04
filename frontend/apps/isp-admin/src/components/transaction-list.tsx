/**
 * transaction-list — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function TransactionList({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'initiated_at', label: 'When' },
      { key: 'msisdn', label: 'Phone' },
      { key: 'amount_minor', label: 'Amount' },
      { key: 'status', label: 'Status' },
      ]}
      emptyTitle="No transactions"
      emptyDetail="Records appear here when they are available."
    />
  );
}
