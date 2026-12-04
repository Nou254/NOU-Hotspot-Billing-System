/** I20 — Notification settings
 * Route: /notifications/settings
 * Application: isp-admin
 * Specification: docs/screens/screen-inventory.md
 */

import { serverApi } from "@nou/ui/src/server/api";
import { AppShell } from '@/components/app-shell';
import { Input } from '@nou/ui/src/components/input';
import { Button } from '@nou/ui/src/components/button';
import { Card } from '@nou/ui/src/components/card';

type Notifications = {
  renewal_reminder_days: number;
  expiry_notice_hours: number;
  grace_started: boolean;
  dunning_enabled: boolean;
  dunning_interval_days: number;
};

export default async function Page() {
  const notifs = await serverApi<Notifications>('isp/settings/notifications');
  const n = notifs ?? {
    renewal_reminder_days: 7,
    expiry_notice_hours: 24,
    grace_started: true,
    dunning_enabled: true,
    dunning_interval_days: 7,
  };

  return (
    <AppShell>
      <header className="app-shell__content-header">
        <p className="app-shell__kicker">Notifications</p>
        <h1 className="app-shell__title">Notification settings</h1>
        <p className="app-shell__desc">
          Configure automated reminders and dunning messages sent to subscribers.
        </p>
      </header>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 'var(--space-5)' }}>
        <Card>
          <h2 className="card__title">Reminders</h2>
          <p className="card__desc">
            Messages sent before subscription renewals and expiry.
          </p>
          <form className="app-form">
            <Input
              label="Renewal reminder (days before)"
              type="number"
              min={1}
              max={30}
              defaultValue={n.renewal_reminder_days}
              hint="Days before renewal to send an SMS reminder."
            />
            <Input
              label="Expiry notice (hours before)"
              type="number"
              min={1}
              max={72}
              defaultValue={n.expiry_notice_hours}
              hint="Hours before expiry to send a final notice."
            />
            <div className="app-form__actions">
              <Button type="submit">Save reminders</Button>
            </div>
          </form>
        </Card>

        <Card>
          <h2 className="card__title">Dunning</h2>
          <p className="card__desc">
            Automated payment reminders for overdue accounts.
          </p>
          <form className="app-form">
            <label className="app-form__check">
              <input
                type="checkbox"
                name="grace_started"
                defaultChecked={n.grace_started}
              />
              <span>Notify when grace period starts</span>
            </label>
            <label className="app-form__check">
              <input
                type="checkbox"
                name="dunning_enabled"
                defaultChecked={n.dunning_enabled}
              />
              <span>Enable dunning messages</span>
            </label>
            <div style={{ marginTop: 'var(--space-3)' }}>
              <Input
                label="Dunning interval (days)"
                type="number"
                min={1}
                max={30}
                defaultValue={n.dunning_interval_days}
                disabled={!n.dunning_enabled}
                hint="How often to send dunning reminders."
              />
            </div>
            <div className="app-form__actions">
              <Button type="submit">Save dunning</Button>
            </div>
          </form>
        </Card>
      </div>
    </AppShell>
  );
}
