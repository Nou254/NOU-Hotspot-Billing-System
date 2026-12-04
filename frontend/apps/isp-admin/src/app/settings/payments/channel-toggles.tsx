"use client";

/** Persists a channel's offered/disabled state via `/api/isp/payment-channels`. */

import { useRouter } from "next/navigation";
import { useState } from "react";

export function ChannelToggles({
  channelId,
  name,
  enabled,
}: {
  channelId: string;
  name: string;
  enabled: boolean;
}) {
  const router = useRouter();
  const [active, setActive] = useState(enabled);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggle = async (next: boolean) => {
    setBusy(true);
    setError(null);
    try {
      const response = await fetch(`/api/isp/payment-channels/${channelId}`, {
        method: "PUT",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ status: next ? "verified" : "disabled" }),
      });
      if (!response.ok) {
        const data = (await response.json()) as { detail?: string };
        setError(data.detail ?? `We could not update ${name}.`);
        return;
      }
      setActive(next);
      router.refresh();
    } catch {
      setError("We could not reach the service. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <label className="switch">
        <input
          type="checkbox"
          checked={active}
          disabled={busy}
          onChange={(event) => void toggle(event.target.checked)}
        />
        <span className="switch-track" />
      </label>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
