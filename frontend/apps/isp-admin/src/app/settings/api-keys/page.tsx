/**
 * I38 — API keys
 * Route: /settings/api-keys
 * Application: isp-admin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="I38"
  title="API keys"
  endpoint="auth/api-keys"
  description="Keys used by integrations. Only a hash is stored; the secret is shown once at creation."
  emptyTitle="No API keys"
  emptyDetail="Create a key for the integration that needs API access."
    />
  );
}
