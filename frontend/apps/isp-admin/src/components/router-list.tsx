/**
 * router-list — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function RouterList({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'name', label: 'Router' },
      { key: 'serial_number', label: 'Serial' },
      { key: 'site_name', label: 'Site' },
      { key: 'status', label: 'Status' },
      ]}
      emptyTitle="No routers enrolled"
      emptyDetail="Records appear here when they are available."
    />
  );
}
