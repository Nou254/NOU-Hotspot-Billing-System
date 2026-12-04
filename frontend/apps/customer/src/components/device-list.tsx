/**
 * device-list — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function DeviceList({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'name', label: 'Device' },
      { key: 'ip_address', label: 'IP address' },
      { key: 'last_seen_at', label: 'Last seen' },
      { key: 'status', label: 'Status' },
      ]}
      emptyTitle="No registered devices"
      emptyDetail="Records appear here when they are available."
    />
  );
}
