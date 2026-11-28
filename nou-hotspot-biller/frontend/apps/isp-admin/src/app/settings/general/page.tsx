'use client';

/** I37 — General settings
 *  Route: /settings/general
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  The ISP’s general and branding settings: the logo, trading name and
 *  contact, plus the per-tenant font. Renders the I37a (default branding)
 *  state when nothing is set.
 */ export default function Page() {

  const settings = {
    name: 'SafariNet ISP',
    logoUrl: 'https://cdn.nouhb.ke/logos/safarinet.svg',
    contactPhone: '+254 700 000 000',
    contactEmail: 'support@safarinet.co.ke',
    timezone: 'Africa/Nairobi',
    fonts: ['Inter', 'sans-serif'],
    branding: 'default',
  };

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    // The real controller persists these values to the tenant record.
  };

  return (
    <main data-screen="I37">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/settings">Settings</a>
          <span className="breadcrumb__sep">/</span>
          <span>General</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Settings</p>
          <h1 className="app-shell__title">General settings</h1>
          <p className="app-shell__desc">
            Identity, contact information and branding shown across the ISP
            console.
          </p>
        </header>

        <div className="card">
          <form className="app-form" method="post" onSubmit={save}>
            <div className="flow-panel__step">
              <span className="flow-panel__step-icon" aria-hidden="true">1</span>
              <div className="flow-panel__step-body">
                <p className="flow-panel__step-title">Identity</p>
                <p className="flow-panel__step-desc">
                  The trading name and contact details shown to subscribers and
                  in platform invoices.
                </p>
              </div>
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="name">Trading name</label>
              <input
                id="name"
                name="name"
                type="text"
                className="app-form__field"
                defaultValue={settings.name}
                placeholder="e.g. SafariNet ISP"
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="contactEmail">Contact email</label>
              <input
                id="contactEmail"
                name="contactEmail"
                type="email"
                className="app-form__field"
                defaultValue={settings.contactEmail}
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="contactPhone">Contact phone</label>
              <input
                id="contactPhone"
                name="contactPhone"
                type="tel"
                className="app-form__field"
                defaultValue={settings.contactPhone}
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="timezone">Time zone</label>
              <select
                id="timezone"
                name="timezone"
                className="app-form__field"
                defaultValue={settings.timezone}
              >
                <option value="Africa/Nairobi">Africa/Nairobi (EAT)</option>
                <option value="UTC">UTC</option>
                <option value="America/New_York">America/New_York</option>
              </select>
            </div>

            <div className="app-form__actions">
              <button type="submit" className="btn btn--primary">
                Save changes
              </button>
            </div>
          </form>
        </div>
      </div>
    </main>
  );
}
