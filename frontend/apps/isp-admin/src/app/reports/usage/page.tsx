/**
 * I23 — Usage report
 * Route: /reports/usage
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I23"
  title="Usage report"
  endpoint="isp/report/trend"
  description="Monthly revenue and usage trend for the last six months."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
