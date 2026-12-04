/**
 * I6 — Live sessions
 * Route: /routers/:id/sessions
 * Application: isp-admin
 *
 * Lists the active and recent sessions authenticated through this router.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <DataView
      screen="I6"
      title="Live sessions"
      endpoint={`isp/routers/${id}/sessions`}
      description="Sessions currently or recently authenticated through this router."
      emptyTitle="No active sessions"
      emptyDetail="New sessions appear here as subscribers connect."
      actions={<a className="btn btn--ghost" href={`/routers/${id}`}>Back to router</a>}
    />
  );
}
