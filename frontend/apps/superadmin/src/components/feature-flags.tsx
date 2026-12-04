/**
 * feature-flags — application-specific component.
 *
 * Editable rollout state for one flag. Saving is explicit and the API records
 * the change in the platform audit log.
 */

"use client";

import { useState } from "react";

export function FeatureFlags({
  flag,
  onSave,
}: {
  flag: { key: string; description: string | null; enabled_globally: boolean; rollout_percent: number };
  onSave: (values: { enabled_globally: boolean; rollout_percent: number }) => Promise<void> | void;
}) {
  const [enabled, setEnabled] = useState(flag.enabled_globally);
  const [percent, setPercent] = useState(flag.rollout_percent);
  const [busy, setBusy] = useState(false);

  return (
    <form
      className="card app-form"
      onSubmit={async (event) => {
        event.preventDefault();
        setBusy(true);
        try {
          await onSave({ enabled_globally: enabled, rollout_percent: percent });
        } finally {
          setBusy(false);
        }
      }}
    >
      <h2 className="card__title mono">{flag.key}</h2>
      <p className="card__desc">{flag.description ?? "No description."}</p>
      <div className="app-form__check">
        <input id={`flag-${flag.key}`} type="checkbox" checked={enabled} onChange={(event) => setEnabled(event.target.checked)} />
        <label htmlFor={`flag-${flag.key}`}>Enabled globally</label>
      </div>
      <div className="app-form__group">
        <label className="app-form__label" htmlFor={`rollout-${flag.key}`}>Rollout percentage</label>
        <input
          id={`rollout-${flag.key}`}
          className="app-form__field"
          type="number"
          min="0"
          max="100"
          value={percent}
          onChange={(event) => setPercent(Number(event.target.value))}
        />
      </div>
      <div className="app-form__actions">
        <button className="btn btn--primary" type="submit" disabled={busy}>
          {busy ? "Saving…" : "Save flag"}
        </button>
      </div>
    </form>
  );
}
