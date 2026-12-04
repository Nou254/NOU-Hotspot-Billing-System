/**
 * cancel-flow — application-specific component.
 *
 * Confirms a subscription cancellation before calling the API. The destructive
 * action is described in words and requires an explicit second tap.
 */

"use client";

import { useState } from "react";

export function CancelFlow({ onCancel }: { onCancel: () => Promise<void> | void }) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);

  return (
    <section className="cp__panel" aria-labelledby="cancel-heading">
      <h2 className="cp__title" id="cancel-heading">Cancel subscription</h2>
      <p className="cp__desc">
        Cancelling stops the next renewal. Your connection stays active until the
        end of the paid period.
      </p>
      {confirming ? (
        <div className="cp__actions">
          <button
            type="button"
            className="button button--danger"
            disabled={busy}
            onClick={async () => {
              setBusy(true);
              try {
                await onCancel();
              } finally {
                setBusy(false);
              }
            }}
          >
            {busy ? "Cancelling…" : "Yes, cancel at period end"}
          </button>
          <button type="button" className="button button--secondary" onClick={() => setConfirming(false)}>
            Keep subscription
          </button>
        </div>
      ) : (
        <div className="cp__actions">
          <button type="button" className="button button--secondary" onClick={() => setConfirming(true)}>
            Cancel at period end
          </button>
        </div>
      )}
    </section>
  );
}
