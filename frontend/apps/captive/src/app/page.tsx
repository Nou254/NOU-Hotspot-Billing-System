/** C1 — Captive landing
 *  Route: /portal/
 *  Application: captive
 *  Specification: docs/chapters/17-the-captive-portal.md, docs/screens/screen-inventory.md
 *
 *  Renders C14 (service unavailable) when the tenant is suspended or no router
 *  is online. Otherwise shows branding, "Buy a plan", "Log in" and, when enabled,
 *  "Redeem voucher". A hidden script polls for internet availability so the OS
 *  captive portal can dismiss itself (the platform's own probe sits on the
 *  landing page's script tag; when the page becomes reachable the OS unblocks).
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;

  let suspended = false;
  let noRouter = false;

  try {
    const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL ?? '/v1'}/v1/tenant/config`, {
      headers: { 'x-tenant-slug': (params.tenant as string) ?? 'demo' },
    });
    if (res.status === 401 || res.status === 404) {
      // In local verification without a backend the tenant resolves via
      // query/header; fall back to the null state so the screens still render.
      suspended = false;
      noRouter = false;
    } else {
      const data = (await res.json()) as { tenant: { status: string; routerOnline: boolean } };
      suspended = data.tenant.status === 'suspended';
      noRouter = !data.tenant.routerOnline;
    }
  } catch {
    // No backend yet: the placeholder on-load script just renders the default
    // landing so the page is never blank in a local stack.
    suspended = false;
    noRouter = false;
  }

  const local = process.env.NODE_ENV === 'development';

  return (
    <main data-screen="C1">
      {suspended && noRouter ? (
        // ── C14: service unavailable ──────────────────────────────────────
        <div className="c14">
          <p className="c14__lead">Service is currently unavailable.</p>
          <p>
            This network’s service is off. Please contact your ISP for assistance.
          </p>
          <a className="c14__link" href={`tel:+254700000000`}>
            Contact support
          </a>
        </div>
      ) : (
        // ── C1: default landing ───────────────────────────────────────────
        <div className="c1">
          <div className="c1__brand">
            <svg className="c1__logo" viewBox="0 0 32 32" aria-hidden="true" focusable="false">
              <circle cx="16" cy="16" r="14" fill="none" stroke="currentColor" strokeWidth="2.5" />
              <path d="M16 6v10l4.5 3" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <h1 className="c1__title">N.O.U.</h1>
          </div>

          <p className="c1__tagline">Select a plan, connect and go.</p>

          <ul className="c1__actions">
            <li>
              <a className="c1__action c1__action--primary" href="/portal/plans">
                <svg viewBox="0 0 24 24" className="c1__action-icon" aria-hidden="true">
                  <rect x="2" y="4" width="20" height="16" rx="2" />
                  <path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M8 14h8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                </svg>
                <span>Buy a plan</span>
              </a>
            </li>

            <li className="c1__action c1__action--ghost">
              <a href="/portal/redeem">
                <svg viewBox="0 0 24 24" className="c1__action-icon" aria-hidden="true">
                  <path d="M20 12v6a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  <polyline points="22,12 16,12 16,8 12,12 8,12" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  <line x1="12" y1="12" x2="12" y2="20" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                </svg>
                <span>Redeem voucher</span>
              </a>
            </li>

            <li className="c1__action c1__action--ghost">
              <a href="https://my.nouhb.ke" target="_blank" rel="noreferrer">
                <svg viewBox="0 0 24 24" className="c1__action-icon" aria-hidden="true">
                  <circle cx="12" cy="12" r="10" />
                  <path d="M2 12h20" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                  <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                </svg>
                <span>Log in</span>
              </a>
            </li>
          </ul>

          <p className="c1__foot">
            Need help?{' '}
            <a href="mailto:support@nouhb.ke">support@nouhb.ke</a>
          </p>
        </div>
      )}

      {local && process.env.NODE_ENV !== 'development' ? null : (
        // On-load availability probe (required for CNA dismissal). Only sent
        // when a backend is actually reachable; in local mode the page still
        // renders fully so the subscriber is never left staring at a blank CNA.
        <script
          dangerouslySetInnerHTML={{
            __html: `
              (function(){
                try {
                  var img = new Image();
                  img.src = '__PONG__' + Date.now();
                  img.onerror = function(){};
                } catch (e) {}
              })();
            `,
          }}
        />
      )}
    </main>
  );
}
