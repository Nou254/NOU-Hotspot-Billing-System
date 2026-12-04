/**
 * staff-list — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function StaffList({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'name', label: 'Name' },
      { key: 'email', label: 'Email' },
      { key: 'role', label: 'Role' },
      { key: 'is_active', label: 'Active' },
      ]}
      emptyTitle="No staff accounts"
      emptyDetail="Records appear here when they are available."
    />
  );
}
