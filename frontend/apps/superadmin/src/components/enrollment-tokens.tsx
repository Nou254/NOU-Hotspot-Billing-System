/**
 * enrollment-tokens — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function EnrollmentTokens({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'router_serial', label: 'Router serial' },
      { key: 'expires_at', label: 'Expires' },
      { key: 'used_at', label: 'Used' },
      { key: 'tenant_id', label: 'Tenant' },
      ]}
      emptyTitle="No enrollment tokens"
      emptyDetail="Records appear here when they are available."
    />
  );
}
