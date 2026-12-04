/** PlanCatalog — captive-portal component.
 *  Renders the C2 plan catalog: one card per published package with the name,
 *  speed tag, data cap, duration, and price; a "Select" anchor routing to
 *  /portal/checkout/:id. Accepts packages as props so it works with or
 *  without a live API in local verification.
 */ export function PlanCatalog({
  packages,
  emptyMessage = 'No plans available. Please contact your ISP for assistance.',
  onBack = '/portal',
}: {
  packages: Array<{
    id: string;
    name: string;
    speed: string;
    cap: string;
    price: string;
    duration: string;
    currency: string;
  }>;
  emptyMessage?: string;
  onBack?: string;
}) {
  if (packages.length === 0) {
    return (
      <div className="c14">
        <p className="c14__lead">No plans available</p>
        <p>{emptyMessage}</p>
        <a className="c14__link" href={onBack}>
          Back to start
        </a>
      </div>
    );
  }

  return (
    <div className="c2">
      <header className="c2__header">
        <div>
          <p className="c2__kicker">Available plans</p>
          <h1 className="c2__title">Choose your connection</h1>
        </div>
        <a className="c2__back" href={onBack}>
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
        <a href={onBack}>Back to start</a>
      </p>
    </div>
  );
}
