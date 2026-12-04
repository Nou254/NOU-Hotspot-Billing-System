/**
 * S25 — Enrollment tokens
 * Route: /enrollment-tokens
 * Application: superadmin
 *
 * Renders the live API resource instead of a static scaffold.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default function Page() {
  return (
    <DataView
  screen="S25"
  title="Enrollment tokens"
  endpoint="superadmin/enrollment-tokens"
  description="Tokens that allow a router to enroll once. Plaintext is returned only at issue."
  emptyTitle="Nothing here yet"
  emptyDetail="Records appear here as soon as they are created."
    />
  );
}
