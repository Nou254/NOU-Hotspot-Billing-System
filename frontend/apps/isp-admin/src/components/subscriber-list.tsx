/**
 * subscriber-list — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function SubscriberList({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'msisdn', label: 'Phone' },
      { key: 'name', label: 'Name' },
      { key: 'status', label: 'Status' },
      { key: 'created_at', label: 'Joined' },
      ]}
      emptyTitle="No subscribers yet"
      emptyDetail="Records appear here when they are available."
    />
  );
}
