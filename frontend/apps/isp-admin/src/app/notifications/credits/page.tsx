/**
 * I29 — SMS credits
 * Route: /notifications/credits
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I29"
  title="SMS credits"
  endpoint="isp/sms/budget"
  description="The SMS budget and the credit balance available to this tenant."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
