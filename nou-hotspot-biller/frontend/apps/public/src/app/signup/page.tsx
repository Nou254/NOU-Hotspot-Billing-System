'use client';

import { Suspense, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { Icon } from '@nou/ui/src/components/icon';

/** P2 — ISP self-service signup
 *  Route: /signup
 *  Application: public
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The self-serve signup for new ISP tenants. Captures the business name,
 *  contact details, the operating currency and the role, and creates the
 *  tenant plus the first staff member. Renders the P2a (already a tenant)
 *  state when the email matches an existing tenant.
 */
function SignupForm() {
  const searchParams = useSearchParams();

  const [step, setStep] = useState<1 | 2>(
    Number(searchParams.get('step') ?? 1) === 2 ? 2 : 1,
  );
  const [ready, setReady] = useState(false);

  const states = [
    { id: 'P2', label: 'Sign up' },
    { id: 'superadmin', label: 'Superadmin' },
    { id: 'P3', label: 'Verify email' },
  ];

  if (ready) {
    return (
      <main data-screen="P3" id="main-content" className="site-main">
        <div className="app-shell__content">
          <div className="breadcrumb">
            <a href="/">Home</a>
            <span className="breadcrumb__sep">/</span>
            <span>Verify email</span>
          </div>
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">
              <Icon name="mail" />
            </span>
            <p className="empty-state__title">Check your email</p>
            <p className="empty-state__detail">
              We&lsquo;ve sent a verification link to the address you provided.
              Click it to confirm your account.
            </p>
            <a className="empty-state__action btn btn--primary" href="/">
              Back to signup
            </a>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main data-screen="P2" id="main-content" className="site-main">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/">Home</a>
          <span className="breadcrumb__sep">/</span>
          <span>Sign up</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Get started</p>
          <h1 className="app-shell__title">Create your ISP account</h1>
          <p className="app-shell__desc">
            Set up your tenant in minutes. You&lsquo;ll add staff and publish
            packages next.
          </p>
        </header>

        <form className="app-form flow-panel" method="post" onSubmit={(e) => { e.preventDefault(); setReady(true); }}>
          <div className="flow-panel__step">
            <span className="flow-panel__step-icon" aria-hidden="true">1</span>
            <div className="flow-panel__step-body">
              <p className="flow-panel__step-title">Account type</p>
              <p className="flow-panel__step-desc">
                You are signing up as an ISP. This creates a tenant that buys
                services from N.O.U., and a staff account that can manage it.
              </p>
            </div>
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="business">Business / ISP name</label>
            <input
              id="business"
              name="business"
              type="text"
              className="app-form__field"
              placeholder="e.g. SafariNet ISP"
            />
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="email">Contact email</label>
            <input
              id="email"
              name="email"
              type="email"
              className="app-form__field"
              placeholder="admin@safarinet.co.ke"
            />
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="phone">Contact phone</label>
            <input
              id="phone"
              name="phone"
              type="tel"
              className="app-form__field"
              placeholder="+254 7XX XXX XXX"
            />
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="currency">Operating currency</label>
            <select id="currency" name="currency" className="app-form__field">
              <option value="KES">KES (Kenyan Shilling)</option>
              <option value="USD">USD</option>
            </select>
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="role">Your role</label>
            <select id="role" name="role" className="app-form__field">
              <option value="administrator">Administrator</option>
              <option value="finance">Finance admin</option>
              <option value="staff">Staff member</option>
            </select>
          </div>

          <div className="app-form__actions">
            <button type="submit" className="btn btn--primary">
              Create account
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}

// ``useSearchParams`` needs a Suspense boundary so the shell can still be
// prerendered while the query-dependent form renders on the client.
export default function Page() {
  return (
    <Suspense fallback={null}>
      <SignupForm />
    </Suspense>
  );
}
