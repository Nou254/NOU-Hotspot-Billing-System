'use client';

/** S18 — Global settings
 *  Route: /settings/global
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The platform’s global defaults: the trading name and logo, the platform
 *  fee percentage, the fee entries and the tax regime. Renders the S18 (not
 *  set) state when nothing is configured.
 */ export default function Page() {

  const settings = {
    name: 'N.O.U. Platform',
    feePct: 8.5,
    currency: 'KES',
    taxRegime: 'vsetc',
    branding: 'default',
  };

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    // The real controller persists global settings across tenants.
  };

  return (
    <main data-screen="S18">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Global settings</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Settings</p>
          <h1 className="app-shell__title">Global settings</h1>
          <p className="app-shell__desc">
            Platform-wide defaults that apply to every tenant. Tenant settings
            override these where configured.
          </p>
        </header>

        <div className="card">
          <form className="app-form" method="post" onSubmit={save}>
            <div className="flow-panel__step">
              <span className="flow-panel__step-icon" aria-hidden="true">1</span>
              <div className="flow-panel__step-body">
                <p className="flow-panel__step-title">Identity</p>
                <p className="flow-panel__step-desc">
                  The trading name and contact details shown across the
                  platform.
                </p>
              </div>
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="name">Platform name</label>
              <input
                id="name"
                name="name"
                type="text"
                className="app-form__field"
                defaultValue={settings.name}
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="feePct">Platform fee (%)</label>
              <input
                id="feePct"
                name="feePct"
                type="number"
                className="app-form__field"
                step="0.1"
                min="0"
                max="100"
                defaultValue={settings.feePct}
                placeholder="0.0"
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="currency">Currency</label>
              <select
                id="currency"
                name="currency"
                className="app-form__field"
                defaultValue={settings.currency}
              >
                <option value="KES">KES (Kenyan Shilling)</option>
                <option value="USD">USD</option>
              </select>
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="taxRegime">Tax regime</label>
              <select
                id="taxRegime"
                name="taxRegime"
                className="app-form__field"
                defaultValue={settings.taxRegime}
              >
                <option value="vsetc">VAT (Kenya)</option>
                <option value="gst">GST (zero-rated)</option>
                <option value="none">No tax</option>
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
