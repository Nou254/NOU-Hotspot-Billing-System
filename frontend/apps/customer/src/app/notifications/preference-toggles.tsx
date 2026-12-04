"use client";

/**
 * The preference switches, as a client component: each change is written to
 * `/api/customer/notification-preferences` so the server state is the truth.
 */

import { useState } from "react";

type Props = {
  emailReminders: boolean;
  smsReminders: boolean;
};

export function PreferenceToggles({ emailReminders, smsReminders }: Props) {
  const [email, setEmail] = useState(emailReminders);
  const [sms, setSms] = useState(smsReminders);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const save = async (channel: "email" | "sms", value: boolean) => {
    setSaving(true);
    setError(null);
    try {
      const response = await fetch("/api/customer/notification-preferences", {
        method: "PUT",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ channel, enabled: value }),
      });
      if (!response.ok) {
        const data = (await response.json()) as { detail?: string };
        setError(data.detail ?? "We could not save that preference.");
        return;
      }
      if (channel === "email") setEmail(value);
      else setSms(value);
    } catch {
      setError("We could not reach the service. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <div className="cp__panel">
        <section className="cp__section">
          <h2>Reminders</h2>
          <div className="cp__toggle">
            <input
              type="checkbox"
              id="emailReminders"
              checked={email}
              disabled={saving}
              onChange={(event) => void save("email", event.target.checked)}
            />
            <label htmlFor="emailReminders">Renewal reminders by email</label>
          </div>
          <div className="cp__toggle">
            <input
              type="checkbox"
              id="smsReminders"
              checked={sms}
              disabled={saving}
              onChange={(event) => void save("sms", event.target.checked)}
            />
            <label htmlFor="smsReminders">Renewal reminders by SMS</label>
          </div>
        </section>

        <section className="cp__section">
          <h2>Alerts</h2>
          <p className="cp__desc">
            Billing and payment alerts always go to both channels: they are the
            only warning before a line is suspended.
          </p>
        </section>
      </div>
      {error ? (
        <div className="cp__state cp__state--error" role="alert">
          <span aria-hidden="true">!</span>
          <div>
            <strong>Preference not saved</strong>
            <p>{error}</p>
          </div>
        </div>
      ) : null}
    </>
  );
}
