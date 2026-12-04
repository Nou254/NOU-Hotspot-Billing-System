/**
 * S16 — SMS gateway
 * Route: /infrastructure/sms
 * Application: superadmin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="S16"
  title="SMS gateway"
  endpoint="superadmin/infrastructure/sms"
  description="SMS providers, sender identities and delivery success rates."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
