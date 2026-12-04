/**
 * payment-methods-form — application-specific component.
 *
 * Starts a direct-debit mandate for the subscriber's phone number. The provider
 * handles the authorisation; the API stores only the returned mandate token.
 */

"use client";

import { useState } from "react";
import { PhoneInput } from "@nou/ui/src/components/phone-input";

export function PaymentMethodsForm({
  onSubmit,
  error,
  busy,
}: {
  onSubmit: (msisdn: string) => Promise<void> | void;
  error?: string;
  busy?: boolean;
}) {
  const [msisdn, setMsisdn] = useState("");
  return (
    <form
      className="cp__form"
      onSubmit={async (event) => {
        event.preventDefault();
        await onSubmit(msisdn);
      }}
    >
      <PhoneInput
        label="M-Pesa phone number"
        value={msisdn}
        onChange={(event) => setMsisdn(event.target.value)}
        error={error}
        required
      />
      <button className="button button--primary" type="submit" disabled={busy}>
        {busy ? "Starting…" : "Set up automatic renewal"}
      </button>
    </form>
  );
}
