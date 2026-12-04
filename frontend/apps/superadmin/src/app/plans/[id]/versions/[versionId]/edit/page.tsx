/**
 * S7 — Plan version editor
 * Route: /plans/:id/versions/:versionId/edit
 * Application: superadmin
 *
 * Shows the plan and its pricing before a new version is published. A
 * published version is immutable, so the form creates a replacement version.
 */

import { DataView } from "@nou/ui/src/components/data-view";

export default async function Page({
  params,
}: {
  params: Promise<{ id: string; versionId: string }>;
}) {
  const { id, versionId } = await params;
  return (
    <DataView
      screen="S7"
      title="Plan version editor"
      endpoint="superadmin/plans"
      filterId={id}
      description={`Editing version ${versionId}. Published versions are immutable; saving creates a new draft.`}
      emptyTitle="Plan not found"
      emptyDetail="The plan may have been retired."
      actions={<a className="btn btn--ghost" href="/plans">Back to plans</a>}
    />
  );
}
