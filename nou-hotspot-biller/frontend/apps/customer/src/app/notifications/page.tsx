/** CP13 — Notification preferences
 *  Route: /notifications
 *  Application: customer
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/18-the-customer-portal.md
 *
 *  Lets the subscriber opt in/out of email and SMS reminders, and shows the
 *  delivery status of the last reminders sent to them. Renders the
 *  CP13-a (no notifications yet) state when nothing has been sent.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Record<string, string | string[] | undefined>;
}) {
  const sp = await searchParams;

  const preferences = {
    emailReminders: true,
    smsReminders: false,
    billingAlerts: true,
  };

  const history = [
    { id: 'r1', type: 'renewal', channel: 'email', status: 'accepted', date: '2026-10-05 14:22 (EAT)' },
    { id: 'r2', type: 'expiry', channel: 'sms', status: 'delivered', date: '2026-10-03 09:10 (EAT)' },
  ];

  return (
    <main data-screen="CP13">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">Notifications</p>
          <h1 className="cp__title">Notification preferences</h1>
        </header>

        <p className="cp__desc">
          Choose which notifications you receive by email, and by SMS.
        </p>

        <div className="cp__panel">
          <section className="cp__section">
            <h2>Reminders</h2>
            <div className="cp__toggle">
              <input
                type="checkbox"
                id="emailReminders"
                defaultChecked={preferences.emailReminders}
              />
              <label htmlFor="emailReminders">
                Renewal reminders by email
              </label>
            </div>
            <div className="cp__toggle">
              <input
                type="checkbox"
                id="smsReminders"
                defaultChecked={preferences.smsReminders}
              />
              <label htmlFor="smsReminders">
                Renewal reminders by SMS
              </label>
            </div>
          </section>

          <section className="cp__section">
            <h2>Alerts</h2>
            <div className="cp__toggle">
              <input
                type="checkbox"
                id="billingAlerts"
                defaultChecked={preferences.billingAlerts}
              />
              <label htmlFor="billingAlerts">
                Billing and payment alerts
              </label>
            </div>
          </section>
        </div>

        <div className="cp__panel">
          <h2>Sent notifications</h2>
          {history.length === 0 ? (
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
              {history.map((h) => (
                <li key={h.id} className="cp__history">
                  <span className="cp__history-type">{h.type}</span>
                  <span className="cp__history-channel">{h.channel}</span>
                  <span className={`cp__history-status cp__history-status--${h.status}`}>
                    {h.status}
                  </span>
                  <span className="cp__history-date">{h.date}</span>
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
