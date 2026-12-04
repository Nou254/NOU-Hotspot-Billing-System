/**
 * I5 — Router detail
 * Route: /routers/:id
 * Application: isp-admin
 *
 * Reads the router row from the live fleet endpoint and shows its control-plane
 * state, firmware and site assignment.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <DataView
      screen="I5"
      title="Router detail"
      endpoint="isp/routers"
      filterId={id}
      description="Control-plane state, firmware and site assignment for this router."
      emptyTitle="Router not found"
      emptyDetail="The router may have been removed, or it belongs to another tenant."
      actions={<a className="btn btn--ghost" href="/routers">Back to routers</a>}
    />
  );
}
