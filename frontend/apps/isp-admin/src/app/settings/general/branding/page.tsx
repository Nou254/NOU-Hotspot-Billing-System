/** I33 — Branding
 *  Route: /settings/branding
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  The ISP’s identity: logo upload and trading name. Position A applies —
 *  the platform theme stays fixed; a tenant supplies only its logo and
 *  trading name.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const sp = await searchParams;

  const logoUrl = (sp.logo as string) ?? 'https://cdn.nouhb.ke/logos/default.svg';

  const upload = async (e: React.FormEvent) => {
    e.preventDefault();
    const file = (e.target as HTMLFormElement).files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append('logo', file);
    const res = await fetch('/isp/settings/branding', {
      method: 'POST',
      headers: { 'x-tenant-slug': (sp.tenant as string) ?? 'demo' },
      body: form,
    });
    if (res.ok) {
      window.location.reload();
    }
  };

  return (
    <main data-screen="I34">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/settings">Settings</a>
          <span className="breadcrumb__sep">/</span>
          <span>Branding</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Settings</p>
          <h1 className="app-shell__title">Branding</h1>
          <p className="app-shell__desc">
            The logo and trading name shown in the ISP console and in the
            subscriber portals.
          </p>
        </header>

        <div className="card">
          <form className="app-form" method="post" encType="multipart/form-data" onSubmit={upload}>
            <div className="flow-panel__step">
              <span className="flow-panel__step-icon" aria-hidden="true">1</span>
              <div className="flow-panel__step-body">
                <p className="flow-panel__step-title">Logo</p>
                <p className="flow-panel__step-desc">
                  Upload a square logo (SVG preferred, PNG accepted). It is
                  displayed at a fixed small size across the platform.
                </p>

                <div className="card">
                  <img
                    className="card__logo"
                    src={logoUrl}
                    alt="Tenant logo"
                    width={64}
                    height={64}
                  />
                  <p className="card__meta">{logoUrl.endsWith('.svg') ? 'Current logo (SVG)' : 'Current logo'}</p>
                </div>

                <div className="app-form__group">
                  <label className="app-form__label" htmlFor="logo">
                    Upload logo
                  </label>
                  <input
                    id="logo"
                    name="logo"
                    type="file"
                    accept=".svg,.png,.jpg,.jpeg"
                  />
                </div>
              </div>
            </div>

            <div className="app-form__actions">
              <button type="submit" className="btn btn--primary">
                Save logo
              </button>
            </div>
          </form>
        </div>
      </div>
    </main>
  );
}
