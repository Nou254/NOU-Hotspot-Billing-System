/**
 * I32 — Staff invite
 * Route: /staff/invite
 * Application: isp-admin
 *
 * Creates a staff account with an explicit role. The API hashes the password
 * and records the creation in the audit log.
 */

import { ResourceForm } from "@nou/ui/src/components/resource-form";

export default function Page() {
  return (
    <main data-screen="I32">
      <div className="app-shell__content">
        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Staff</p>
          <h1 className="app-shell__title">Invite a colleague</h1>
          <p className="app-shell__desc">
            Roles control what the account can see and change. Owners and admins
            can invite; read-only accounts cannot make changes.
          </p>
        </header>

        <ResourceForm
          title="New staff account"
          endpoint="isp/staff"
          submitLabel="Create account"
          successMessage="Staff account created."
          redirectTo="/staff"
          fields={[
            { name: "name", label: "Full name", required: true },
            { name: "email", label: "Email", type: "email", required: true },
            { name: "password", label: "Temporary password", type: "password", required: true, hint: "At least 8 characters." },
            {
              name: "role",
              label: "Role",
              type: "select",
              required: true,
              defaultValue: "isp_staff",
              options: [
                { value: "isp_admin", label: "Administrator" },
                { value: "isp_staff", label: "Staff" },
                { value: "isp_readonly", label: "Read only" },
              ],
            },
          ]}
        />
      </div>
    </main>
  );
}
