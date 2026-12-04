/**
 * I36 — Tenant branding.
 * Route: /settings/branding
 * Application: isp-admin
 * Specification: docs/screens/screen-inventory.md
 */

import { serverApi } from "@nou/ui/src/server/api";
import { Input } from '@nou/ui/src/components/input';
import { Button } from '@nou/ui/src/components/button';

type Branding = {
  brand_name: string;
  brand_color: string;
  logo_url: string | null;
};

export default async function Page() {
  const branding = await serverApi<Branding>('isp/settings/branding');
  const b = branding ?? { brand_name: 'My ISP', brand_color: '#087EAD', logo_url: null };

  return (
    <main data-screen="I36">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Settings</span>
          <span className="breadcrumb__sep">/</span>
          <span>Branding</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Appearance</p>
          <h1 className="app-shell__title">Branding</h1>
          <p className="app-shell__desc">
            Customise how your ISP appears to subscribers in the portal.
          </p>
        </header>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 'var(--space-5)' }}>
          <div className="card">
            <h2 className="card__title">Brand identity</h2>
            <p className="card__desc">
              Your ISP's name and colours shown to subscribers.
            </p>
            <form className="app-form">
              <Input
                label="Brand name"
                defaultValue={b.brand_name}
                placeholder="My ISP"
                hint="Shown in the portal header and emails."
              />
              <Input
                label="Brand colour"
                type="color"
                defaultValue={b.brand_color}
                hint="Primary colour used in the captive portal."
              />
              <div className="app-form__actions">
                <Button type="submit">Save branding</Button>
              </div>
            </form>
          </div>

          <div className="card">
            <h2 className="card__title">Logo</h2>
            <p className="card__desc">
              Upload your ISP's logo for the portal.
            </p>
            <div style={{ border: '1px dashed var(--color-border-default)', borderRadius: 'var(--radius-md)', padding: 'var(--space-5)', textAlign: 'center' }}>
              {b.logo_url ? (
                <img
                  src={b.logo_url}
                  alt="Current logo"
                  style={{ maxWidth: '120px', maxHeight: '120px' }}
                />
              ) : (
                <div style={{ padding: 'var(--space-5)' }}>
                  <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="var(--color-text-muted)" strokeWidth="1.75">
                    <rect x="3" y="3" width="18" height="18" rx="2" />
                    <circle cx="8.5" cy="8.5" r="1.5" />
                    <path d="m21 15-5-5L5 21" />
                  </svg>
                  <p style={{ marginTop: 'var(--space-3)', color: 'var(--color-text-muted)' }}>
                    No logo uploaded yet
                  </p>
                </div>
              )}
              <p style={{ marginTop: 'var(--space-3)', fontSize: 'var(--font-size-sm)', color: 'var(--color-text-muted)' }}>
                PNG or SVG, max 200KB
              </p>
              <Button variant="ghost" style={{ marginTop: 'var(--space-3)' }}>
                Upload new logo
              </Button>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}

