"use client";

/** Cancels one mandate through `/api/customer/payment-methods/{id}`. */

import { useRouter } from "next/navigation";
import { useState } from "react";

export function MandateControls({
  mandateId,
  label,
}: {
  mandateId: string;
  label: string;
}) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const cancel = async () => {
    setBusy(true);
    setError(null);
    try {
      const response = await fetch(`/api/customer/payment-methods/${mandateId}`, {
        method: "DELETE",
      });
      if (!response.ok) {
        const data = (await response.json()) as { detail?: string };
        setError(data.detail ?? "We could not cancel that mandate.");
        return;
      }
      router.refresh();
    } catch {
      setError("We could not reach the service. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <button
        type="button"
        className="cp__method-remove"
        aria-label={label}
        disabled={busy}
        onClick={() => void cancel()}
      >
        {busy ? "Cancelling…" : "Cancel mandate"}
      </button>
      {error ? (
        <p className="cp__method-detail" role="alert">
          {error}
        </p>
      ) : null}
    </>
  );
}
