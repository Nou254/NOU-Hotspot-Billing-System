/**
 * S4 — Tenant onboarding
 * Route: /tenants/onboard
 * Application: superadmin
 *
 * Creates a tenant, its schema and its owner account. The API returns the
 * tenant id; the owner then receives sign-in instructions.
 */

import { ResourceForm } from "@nou/ui/src/components/resource-form";

export default function Page() {
  return (
    <main data-screen="S4">
      <div className="app-shell__content">
        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Tenants</p>
          <h1 className="app-shell__title">Onboard a tenant</h1>
          <p className="app-shell__desc">
            Each tenant gets an isolated schema and a workspace subdomain.
            Provisioning is idempotent by subdomain.
          </p>
        </header>

        <ResourceForm
          title="Tenant details"
          endpoint="superadmin/tenants"
          submitLabel="Create tenant"
          successMessage="Tenant created. The owner can now sign in."
          redirectTo="/tenants"
          fields={[
            { name: "name", label: "Trading name", required: true },
            { name: "subdomain", label: "Workspace subdomain", required: true, hint: "Lowercase letters, digits and hyphens." },
            { name: "contact_email", label: "Owner email", type: "email", required: true },
            { name: "plan_id", label: "Plan ID", hint: "Optional; the tenant can choose a plan later." },
          ]}
        />
      </div>
    </main>
  );
}
