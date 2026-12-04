/**
 * dispute-queue — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function DisputeQueue({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'created_at', label: 'Opened' },
      { key: 'tenant_id', label: 'Tenant' },
      { key: 'invoice_id', label: 'Invoice' },
      { key: 'status', label: 'Status' },
      ]}
      emptyTitle="No open disputes"
      emptyDetail="Records appear here when they are available."
    />
  );
}
