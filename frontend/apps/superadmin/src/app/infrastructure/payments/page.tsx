/**
 * S15 — Payment gateway
 * Route: /infrastructure/payments
 * Application: superadmin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="S15"
  title="Payment gateway"
  endpoint="superadmin/infrastructure/payments"
  description="Payment providers configured for the platform and their verification state."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
