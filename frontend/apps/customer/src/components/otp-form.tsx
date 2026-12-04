/**
 * otp-form — application-specific component.
 *
 * Collects the one-time code sent to the subscriber. The parent submits it and
 * supplies any server error; the code is never persisted.
 */

"use client";

import { useState } from "react";
import { OtpInput } from "@nou/ui/src/components/otp-input";

export function OtpForm({
  onSubmit,
  error,
  busy,
}: {
  onSubmit: (code: string) => Promise<void> | void;
  error?: string;
  busy?: boolean;
}) {
  const [code, setCode] = useState("");
  return (
    <form
      className="cp__form cp__form--otp"
      onSubmit={async (event) => {
        event.preventDefault();
        await onSubmit(code);
      }}
    >
      <OtpInput value={code} onChange={setCode} label="Verification code" error={error} />
      <button className="button button--primary" type="submit" disabled={busy || code.length < 6}>
        {busy ? "Verifying…" : "Verify"}
      </button>
    </form>
  );
}
