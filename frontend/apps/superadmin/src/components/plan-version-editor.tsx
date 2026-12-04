/**
 * plan-version-editor — application-specific component.
 *
 * Edits the fees of one plan. Published versions are immutable, so the page
 * treats a save as a new version.
 */

"use client";

import { useState } from "react";

export function PlanVersionEditor({
  plan,
  onSave,
}: {
  plan: { name: string; monthly_fee_minor: number; per_subscriber_fee_minor: number };
  onSave: (values: { monthly_fee_minor: number; per_subscriber_fee_minor: number }) => Promise<void> | void;
}) {
  const [monthly, setMonthly] = useState(String(plan.monthly_fee_minor / 100));
  const [perSubscriber, setPerSubscriber] = useState(String(plan.per_subscriber_fee_minor / 100));
  const [busy, setBusy] = useState(false);

  return (
    <form
      className="card app-form"
      onSubmit={async (event) => {
        event.preventDefault();
        setBusy(true);
        try {
          await onSave({
            monthly_fee_minor: Math.round(Number(monthly) * 100),
            per_subscriber_fee_minor: Math.round(Number(perSubscriber) * 100),
          });
        } finally {
          setBusy(false);
        }
      }}
    >
      <h2 className="card__title">{plan.name}</h2>
      <div className="app-form__group">
        <label className="app-form__label" htmlFor="monthly-fee">Monthly fee (KES)</label>
        <input id="monthly-fee" className="app-form__field" type="number" min="0" step="0.01" value={monthly} onChange={(event) => setMonthly(event.target.value)} />
      </div>
      <div className="app-form__group">
        <label className="app-form__label" htmlFor="per-subscriber">Per-subscriber fee (KES)</label>
        <input id="per-subscriber" className="app-form__field" type="number" min="0" step="0.01" value={perSubscriber} onChange={(event) => setPerSubscriber(event.target.value)} />
      </div>
      <div className="app-form__actions">
        <button className="btn btn--primary" type="submit" disabled={busy}>
          {busy ? "Saving…" : "Publish new version"}
        </button>
      </div>
    </form>
  );
}
