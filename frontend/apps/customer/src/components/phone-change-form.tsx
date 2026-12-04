/**
 * phone-change-form — application-specific component.
 *
 * Two stages: request a code for the new number, then verify it. The API
 * enforces the same flow and expires the request.
 */

"use client";

import { useState } from "react";
import { PhoneInput } from "@nou/ui/src/components/phone-input";
import { OtpInput } from "@nou/ui/src/components/otp-input";

export function PhoneChangeForm({
  onRequest,
  onVerify,
  error,
}: {
  onRequest: (msisdn: string) => Promise<void> | void;
  onVerify: (code: string) => Promise<void> | void;
  error?: string;
}) {
  const [msisdn, setMsisdn] = useState("");
  const [code, setCode] = useState("");
  const [stage, setStage] = useState<"number" | "code">("number");

  return (
    <div className="cp__panel">
      {stage === "number" ? (
        <form
          className="cp__form"
          onSubmit={async (event) => {
            event.preventDefault();
            await onRequest(msisdn);
            setStage("code");
          }}
        >
          <PhoneInput
            label="New phone number"
            value={msisdn}
            onChange={(event) => setMsisdn(event.target.value)}
            error={error}
            required
          />
          <button className="button button--primary" type="submit">Send code</button>
        </form>
      ) : (
        <form
          className="cp__form cp__form--otp"
          onSubmit={async (event) => {
            event.preventDefault();
            await onVerify(code);
          }}
        >
          <OtpInput value={code} onChange={setCode} label="Code sent to the new number" error={error} />
          <button className="button button--primary" type="submit" disabled={code.length < 6}>
            Confirm change
          </button>
        </form>
      )}
    </div>
  );
}
