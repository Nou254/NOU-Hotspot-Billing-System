/**
 * I13 — Voucher generator
 * Route: /vouchers/generate
 * Application: isp-admin
 *
 * Creates a voucher batch. The API returns plaintext PINs exactly once.
 */

import { ResourceForm } from "@nou/ui/src/components/resource-form";

export default function Page() {
  return (
    <main data-screen="I13">
      <div className="app-shell__content">
        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Vouchers</p>
          <h1 className="app-shell__title">Generate vouchers</h1>
          <p className="app-shell__desc">
            A batch is written atomically. The response is the only time the
            plaintext PINs exist, so print or export them immediately.
          </p>
        </header>

        <ResourceForm
          title="New voucher batch"
          description="Choose the package version the voucher activates and the quantity to issue."
          endpoint="isp/vouchers/batches"
          submitLabel="Create batch"
          successMessage="Batch created. The plaintext PINs are in the API response."
          redirectTo="/vouchers"
          fields={[
            { name: "name", label: "Batch name", required: true, placeholder: "December agent batch" },
            { name: "package_version_id", label: "Package version ID", required: true, hint: "Copy the version id from the package catalogue." },
            { name: "quantity", label: "Quantity", type: "number", required: true, min: 1, max: 5000, defaultValue: 50 },
            { name: "value_minor", label: "Face value", type: "currency", required: true, defaultValue: 49900 },
            { name: "prefix", label: "Code prefix", defaultValue: "NOU" },
            { name: "expires_in_days", label: "Expires after (days)", type: "number", min: 1, max: 3650 },
          ]}
        />
      </div>
    </main>
  );
}
