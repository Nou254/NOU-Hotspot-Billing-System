/** CP13 — Notification preferences
 *  Route: /notifications
 *  Application: customer
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/18-the-customer-portal.md
 *
 *  Lets the subscriber opt in/out of email and SMS reminders, and shows the
 *  delivery status of the last reminders sent to them. Renders the
 *  CP13-a (no notifications yet) state when nothing has been sent.
 */

import { formatNairobi, serverApi } from "@nou/ui/src/server/api";
import { PreferenceToggles } from "./preference-toggles";

type PreferenceRow = { channel: string; enabled: boolean };
type Delivery = {
  id: string;
  channel: string;
  template_key: string;
  status: string;
  created_at: string;
};

export default async function Page() {
  const [preferences, history] = await Promise.all([
    serverApi<{ items: PreferenceRow[] }>("customer/notification-preferences"),
    serverApi<{ items: Delivery[] }>("customer/notifications?limit=20"),
  ]);

  const enabled = new Map(
    (preferences?.items ?? []).map((row) => [row.channel, row.enabled]),
  );
  const current = {
    emailReminders: enabled.get("email") ?? true,
    smsReminders: enabled.get("sms") ?? false,
  };
  const deliveries = history?.items ?? [];

  return (
    <main data-screen="CP8">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">Notifications</p>
          <h1 className="cp__title">Notification preferences</h1>
        </header>

        <p className="cp__desc">
          Choose which notifications you receive by email, and by SMS.
        </p>

        <PreferenceToggles
          emailReminders={current.emailReminders}
          smsReminders={current.smsReminders}
        />

        <div className="cp__panel">
          <h2>Sent notifications</h2>
          {deliveries.length === 0 ? (
            <div className="cp__state cp__state--empty">
              <span aria-hidden="true">⊘</span>
              <div>
                <strong>No notifications sent yet</strong>
                <p>
                  When we send you reminders, their delivery status will appear
                  here.
                </p>
              </div>
            </div>
          ) : (
            <ul className="cp__history-list">
              {deliveries.map((entry) => (
                <li key={entry.id} className="cp__history">
                  <span className="cp__history-type">{entry.template_key}</span>
                  <span className="cp__history-channel">{entry.channel}</span>
                  <span
                    className={`cp__history-status cp__history-status--${entry.status}`}
                  >
                    {entry.status}
                  </span>
                  <span className="cp__history-date">
                    {formatNairobi(entry.created_at)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="cp__actions">
          <a className="cp__link" href="/dashboard">
            Back to dashboard
          </a>
        </div>
      </div>
    </main>
  );
}
