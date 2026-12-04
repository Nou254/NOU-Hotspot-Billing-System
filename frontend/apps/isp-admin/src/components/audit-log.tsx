/**
 * audit-log — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function AuditLog({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'created_at', label: 'When' },
      { key: 'actor_type', label: 'Actor' },
      { key: 'action', label: 'Action' },
      { key: 'entity_type', label: 'Entity' },
      ]}
      emptyTitle="No audit entries"
      emptyDetail="Records appear here when they are available."
    />
  );
}
