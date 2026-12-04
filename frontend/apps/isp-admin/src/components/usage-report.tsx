/**
 * usage-report — application-specific component.
 *
 * A compact table of monthly usage rows already returned by the report API.
 */

import { RecordList } from "@nou/ui/src/components/record-list";

export function UsageReport({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <RecordList
      rows={rows}
      columns={[
        { key: "month", label: "Month" },
        { key: "sessions", label: "Sessions" },
        { key: "bytes_in", label: "Download" },
        { key: "bytes_out", label: "Upload" },
      ]}
      emptyTitle="No usage recorded"
      emptyDetail="Usage appears after the first completed session."
    />
  );
}
