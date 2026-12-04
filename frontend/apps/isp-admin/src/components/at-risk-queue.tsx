/**
 * at-risk-queue — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function AtRiskQueue({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'msisdn', label: 'Phone' },
      { key: 'name', label: 'Subscriber' },
      { key: 'state', label: 'State' },
      { key: 'period_end', label: 'Renews' },
      ]}
      emptyTitle="No at-risk subscribers"
      emptyDetail="Records appear here when they are available."
    />
  );
}
