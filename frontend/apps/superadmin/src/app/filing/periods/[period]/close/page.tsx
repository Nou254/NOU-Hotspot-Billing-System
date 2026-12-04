/**
 * S22 — Period close
 * Route: /filing/periods/:period/close
 * Application: superadmin
 *
 * Records the filing reference for a period. Closing is explicit and audited.
 */

import { ResourceForm } from "@nou/ui/src/components/resource-form";

export default async function Page({ params }: { params: Promise<{ period: string }> }) {
  const { period } = await params;
  return (
    <main data-screen="S22">
      <div className="app-shell__content">
        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Filing</p>
          <h1 className="app-shell__title">Close {period}</h1>
          <p className="app-shell__desc">
            Closing records the filing reference against the period. The figures
            remain available for audit.
          </p>
        </header>
        <ResourceForm
          title={`Close ${period}`}
          endpoint={`superadmin/filing/${period}/close`}
          submitLabel="Close period"
          successMessage="Period closed."
          redirectTo="/filing/periods"
          fields={[
            { name: "reference", label: "Filing reference", required: true },
            { name: "notes", label: "Notes", type: "textarea" },
          ]}
        />
      </div>
    </main>
  );
}
