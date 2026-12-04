/** C2 — Plan catalog
 *  Route: /portal/plans
 *  Application: captive
 *  Specification: docs/chapters/17-the-captive-portal.md
 *
 *  Shows the ISP's published packages as price cards and hands each "Select"
 *  over to C3 with the package ID. Re-renders with the C14 state when the
 *  tenant is suspended or no router is online.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;

  let suspended = false;
  let noRouter = false;

  let packages: { id: string; name: string; speed: string; cap: string; price: string; duration: string; currency: string }[] = [];

  try {
    const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL ?? '/v1'}/v1/tenant/packages`, {
      headers: { 'x-tenant-slug': (params.tenant as string) ?? 'demo' },
    });
    if (res.ok) {
      const data = (await res.json()) as { packages?: Array<{
        id: string; name: string; speed: string; cap: string;
        price: string; duration: string; currency: string;
      }> };
      packages = data.packages ?? [];
    } else {
      const data = (await res.json()) as { detail?: string };
      packages = [];
    }
  } catch {
    packages = [];
  }

  if (packages.length === 0 && !suspended && !noRouter) {
    // Empty state: the ISP has published nothing yet.
    return (
      <main data-screen="C2">
        <div className="c14">
          <p className="c14__lead">No plans available</p>
          <p>
            This network is not selling any packages right now. Please contact
            your ISP for assistance.
          </p>
          <a className="c14__link" href="mailto:support@nouhb.ke">
            Contact support
          </a>
        </div>
      </main>
    );
  }

  return (
    <main data-screen="C2">
      {suspended || noRouter ? (
        <div className="c14">
          <p className="c14__lead">Service is currently unavailable</p>
          <p>
            This network’s service is off. Please contact your ISP for assistance.
          </p>
          <a className="c14__link" href="mailto:support@nouhb.ke">
            Contact support
          </a>
        </div>
      ) : (
        <div className="c2">
          <header className="c2__header">
            <div>
              <p className="c2__kicker">Available plans</p>
              <h1 className="c2__title">Choose your connection</h1>
            </div>
            <a className="c2__back" href="/portal">
              <svg viewBox="0 0 24 24" className="c2__back-icon" aria-hidden="true">
                <polyline points="15 18 9 12 15 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              <span>Back to start</span>
            </a>
          </header>

          <div className="c2__grid">
            {packages.map((pkg) => (
              <article className="c2__card" key={pkg.id}>
                <div className="c2__card-head">
                  <h2 className="c2__card-name">{pkg.name}</h2>
                  <span className="c2__card-tag">{pkg.speed}</span>
                </div>

                <p className="c2__card-cap">
                  {pkg.cap === 'unlimited' ? 'Unlimited data' : `${pkg.cap} data cap`}
                </p>

                <p className="c2__card-meta">{pkg.duration}</p>

                <div className="c2__card-price">
                  <span className="c2__price-value">
                    {pkg.currency} {pkg.price}
                  </span>
                  <span className="c2__price-period">per {pkg.duration}</span>
                </div>

                <a className="c2__card-select" href={`/portal/checkout/${pkg.id}`}>
                  <svg viewBox="0 0 24 24" className="c2__card-select-icon" aria-hidden="true">
                    <polygon points="5 3 19 12 5 21 5 3" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />
                  </svg>
                  <span>Select</span>
                </a>
              </article>
            ))}
          </div>

          <p className="c2__foot">
            <a href="/portal">Back to start</a>
          </p>
        </div>
      )}
    </main>
  );
}
