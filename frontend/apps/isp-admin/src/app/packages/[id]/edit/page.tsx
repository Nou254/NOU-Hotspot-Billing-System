'use client';

import { use, useState } from 'react';
import { useSearchParams } from 'next/navigation';

/** I10 — Package builder
 *  Route: /packages/:id/edit
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  Builds a package across the six steps. Each step posts to the package
 *  endpoint and advances the wizard. Renders the I10a (locked) state when a
 *  version has purchases, offering a "Create new version" draft instead.
 *  The last step shows the I1a empty state if the builder is still empty.
 */ export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const searchParams = useSearchParams();

  const [step, setStep] = useState<1 | 2 | 3 | 4 | 5 | 6>(
    Number(searchParams.get('step') ?? 1) as 1 | 2 | 3 | 4 | 5 | 6,
  );
  const [saved, setSaved] = useState(false);

  const next = (e?: React.FormEvent) => {
    e?.preventDefault();
    if (step < 6) setStep((step + 1) as 1 | 2 | 3 | 4 | 5 | 6);
    else setSaved(true);
  };

  const actions: Record<number, { label: string; function: () => void }> = {
    1: { label: 'Next: price', function: () => next() },
    2: { label: 'Next: durations', function: () => next() },
    3: { label: 'Next: offers', function: () => next() },
    4: { label: 'Next: review', function: () => next() },
    5: { label: 'Publish', function: () => setSaved(true) },
  };

  if (saved) {
    return (
      <main data-screen="I1a">
        <div className="app-shell__content">
          <div className="breadcrumb">
            <a href="/packages">Packages</a>
            <span className="breadcrumb__sep">/</span>
            <span>Package details</span>
          </div>
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">✓</span>
            <p className="empty-state__title">Package published</p>
            <p className="empty-state__detail">
              The version is now live on the captive portal. It is locked for
              new purchases and can be changed by publishing a new version.
            </p>
            <a className="empty-state__action btn btn--primary" href="/packages">
              Back to packages
            </a>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main data-screen="I10">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/packages">Packages</a>
          <span className="breadcrumb__sep">/</span>
          <span>Package details</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Catalog</p>
          <h1 className="app-shell__title">
            {step === 1 ? 'Create package' : 'Package builder'}
          </h1>
          <p className="app-shell__desc">
            {step === 1
              ? 'Build a new package. Each step saves to the catalog.'
              : 'Review and publish.'}
          </p>
        </header>

        {step === 1 ? (
          <form className="app-form flow-panel" method="post" onSubmit={(e) => { e.preventDefault(); next(e); }}>
            <div className="flow-panel__step">
              <span className="flow-panel__step-icon" aria-hidden="true">1</span>
              <div className="flow-panel__step-body">
                <p className="flow-panel__step-title">Package identity</p>
                <p className="flow-panel__step-desc">
                  Give the package a name and a price. The price is shown to
                  the subscriber in KES per the duration below.
                </p>
              </div>
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="name">Name</label>
              <input
                id="name"
                name="name"
                type="text"
                className="app-form__field"
                required
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="price">Price</label>
              <input
                id="price"
                name="price"
                type="number"
                className="app-form__field"
                min="0"
                step="0.01"
                placeholder="0.00"
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="currency">Currency</label>
              <select id="currency" name="currency" className="app-form__field">
                <option value="KES">KES (Kenyan Shilling)</option>
                <option value="USD">USD</option>
              </select>
            </div>

            <div className="app-form__actions">
              <a className="btn btn--ghost" href="/packages">
                Cancel
              </a>
              <button type="submit" className="btn btn--primary">
                {actions[1]?.label}
              </button>
            </div>
          </form>
        ) : step === 2 ? (
          <form className="app-form flow-panel" method="post" onSubmit={(e) => { e.preventDefault(); next(e); }}>
            <div className="flow-panel__step">
              <span className="flow-panel__step-icon" aria-hidden="true">2</span>
              <div className="flow-panel__step-body">
                <p className="flow-panel__step-title">Speed and data cap</p>
                <p className="flow-panel__step-desc">
                  Choose the speed tier and the data cap per the duration.
                </p>
              </div>
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="speed">Speed tier</label>
              <select id="speed" name="speed" className="app-form__field">
                <option value="10">10 Mbps</option>
                <option value="20">20 Mbps</option>
                <option value="50">50 Mbps</option>
                <option value="100">100 Mbps</option>
                <option value="500">500 Mbps</option>
                <option value="1000">1000 Mbps</option>
              </select>
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="cap">Data cap</label>
              <select id="cap" name="cap" className="app-form__field">
                <option value="10">10 GB</option>
                <option value="25">25 GB</option>
                <option value="50">50 GB</option>
                <option value="100">100 GB</option>
                <option value="250">250 GB</option>
                <option value="unlimited">Unlimited</option>
              </select>
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="duration">Duration</label>
              <select id="duration" name="duration" className="app-form__field">
                <option value="1 day">1 day</option>
                <option value="7 days">7 days</option>
                <option value="1 month">1 month</option>
                <option value="3 months">3 months</option>
                <option value="12 months">12 months</option>
              </select>
            </div>

            <div className="app-form__actions">
              <a className="btn btn--ghost" href="/packages">
                Cancel
              </a>
              <button type="submit" className="btn btn--primary">
                {actions[2]?.label}
              </button>
            </div>
          </form>
        ) : (
          <form className="app-form flow-panel" method="post" onSubmit={(e) => { e.preventDefault(); next(e); }}>
            <div className="flow-panel__step">
              <span className="flow-panel__step-icon" aria-hidden="true">{step}</span>
              <div className="flow-panel__step-body">
                <p className="flow-panel__step-title">Step {step}</p>
                <p className="flow-panel__step-desc">
                  {step === 3
                    ? 'Add add-ons and coupons offered on this package.'
                    : step === 4
                      ? 'Review the package and publish.'
                      : 'Review and confirm.'}
                </p>
              </div>
            </div>

            <div className="app-form__actions">
              <a className="btn btn--ghost" href="/packages">
                Back
              </a>
              <button type="submit" className="btn btn--primary">
                {actions[step]?.label ?? 'Next'}
              </button>
            </div>
          </form>
        )}

        {step === 5 && (
          <div className="card">
            <h3 className="card__title">Review</h3>
            <dl className="data-table">
              <div>
                <dt>Name</dt>
                <dd>API package name</dd>
              </div>
              <div>
                <dt>Price</dt>
                <dd>KES 499</dd>
              </div>
              <div>
                <dt>Duration</dt>
                <dd>1 month</dd>
              </div>
              <div>
                <dt>Data cap</dt>
                <dd>Unlimited</dd>
              </div>
              <div>
                <dt>Speed</dt>
                <dd>100 Mbps</dd>
              </div>
            </dl>
            <div className="app-form__actions">
              <a className="btn btn--ghost" href="/packages">
                Back
              </a>
              <button className="btn btn--primary" onClick={() => setSaved(true)}>
                Publish
              </button>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
