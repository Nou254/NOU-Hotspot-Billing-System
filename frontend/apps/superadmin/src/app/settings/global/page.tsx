/**
 * S7 — Global settings.
 * Route: /settings/global
 * Application: superadmin
 *
 * Platform-wide settings and configuration.
 */

import { serverApi } from '@nou/ui/src/server/api';
import { AppShell } from '@/components/app-shell';
import { Input } from '@nou/ui/src/components/input';
import { Button } from '@nou/ui/src/components/button';

type Settings = {
  platform_name: string;
  support_email: string;
  support_phone: string;
  tax_rate_percent: number;
};

export default async function Page() {
  const settings = await serverApi<Settings>('superadmin/settings');
  const s = settings ?? {
    platform_name: 'N.O.U. Digital Systems',
    support_email: 'support@nou.ke',
    support_phone: '+254 700 000 000',
    tax_rate_percent: 16,
  };

  return (
    <AppShell>
      <header className="app-shell__content-header">
        <p className="app-shell__kicker">Platform</p>
        <h1 className="app-shell__title">Global settings</h1>
        <p className="app-shell__desc">
          Platform-wide configuration for the N.O.U. Hotspot Biller.
        </p>
      </header>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 'var(--space-5)' }}>
        <div className="card">
          <h2 className="card__title">Platform identity</h2>
          <p className="card__desc">
            How the platform presents itself to ISP tenants.
          </p>
          <form className="app-form">
            <Input
              label="Platform name"
              defaultValue={s.platform_name}
              placeholder="N.O.U. Digital Systems"
            />
            <Input
              label="Support email"
              type="email"
              defaultValue={s.support_email}
              placeholder="support@nou.ke"
            />
            <Input
              label="Support phone"
              type="tel"
              defaultValue={s.support_phone}
              placeholder="+254 700 000 000"
            />
            <div className="app-form__actions">
              <Button type="submit">Save changes</Button>
            </div>
          </form>
        </div>

        <div className="card">
          <h2 className="card__title">Tax configuration</h2>
          <p className="card__desc">
            VAT settings for platform invoices.
          </p>
          <form className="app-form">
            <Input
              label="VAT rate (%)"
              type="number"
              step="0.1"
              min={0}
              max={100}
              defaultValue={s.tax_rate_percent}
              hint="Kenya VAT is 16%. Set to 0 for tax-exempt tenants."
            />
            <div className="app-form__actions">
              <Button type="submit">Save changes</Button>
            </div>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
