/**
 * tenant-list — application-specific component.
 *
 * Presentational list over rows loaded by the page. The page owns the request,
 * so this component stays usable in server and client trees.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function TenantList({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: 'name', label: 'Tenant' },
      { key: 'subdomain', label: 'Workspace' },
      { key: 'plan_name', label: 'Plan' },
      { key: 'status', label: 'Status' },
      ]}
      emptyTitle="No tenants onboarded"
      emptyDetail="Records appear here when they are available."
    />
  );
}
