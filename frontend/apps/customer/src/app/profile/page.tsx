'use client';

/** CP8 — Profile
 *  Route: /profile
 *  Application: customer
 *  Specification: docs/chapters/18-the-customer-portal.md
 *
 *  Name and email are edited inline. The phone number is read-only here:
 *  changing it requires the CP8b double-verification flow. CP8a shows while
 *  an added email address is still unverified.
 */

import { Icon } from '@nou/ui/src/components/icon';

import { use, useState } from 'react';

export default function Page({ searchParams }: { searchParams: Promise<{ tenant?: string }> }) {
  const query = use(searchParams);
  const tenant = query.tenant ?? 'demo';

  const [name, setName] = useState('Jamila Otieno');
  const [email, setEmail] = useState('jamila@example.com');
  const [emailVerified, setEmailVerified] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setStatus(null);
    setSaving(true);

    try {
      const res = await fetch('/api/customer/profile', {
        method: 'PATCH',
        headers: {
          'content-type': 'application/json',
          'x-tenant-slug': tenant,
        },
        body: JSON.stringify({ name, email }),
      });

      setStatus(res.ok ? 'Your profile has been saved.' : 'We could not save your profile.');
      if (res.ok) setEmailVerified(false);
    } catch {
      setStatus('We could not save your profile.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <main data-screen="CP9">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">Account</p>
          <h1 className="cp__title">Profile</h1>
        </header>

        {!emailVerified ? (
          // ── CP8a: email verification pending ──────────────────────────
          <div className="cp__state-banner cp__state-banner--email" role="status">
            <Icon name="mail" size={20} />
            <div>
              <strong>Verify your email address</strong>
              <p>
                We sent a verification link to {email}. Open it to confirm the
                address and receive receipts by email.
              </p>
            </div>
          </div>
        ) : null}

        <section className="cp__panel">
          <form className="cp__form cp__form--edit" onSubmit={save} noValidate>
            <div className="cp__field">
              <label htmlFor="name">Full name</label>
              <input
                id="name"
                name="name"
                type="text"
                autoComplete="name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                required
              />
            </div>

            <div className="cp__field">
              <label htmlFor="email">Email address</label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </div>

            <button type="submit" className="cp__submit" disabled={saving}>
              {saving ? 'Saving…' : 'Save changes'}
            </button>
          </form>

          {status ? (
            <p className="cp__desc" role="status">
              {status}
            </p>
          ) : null}
        </section>

        <section className="cp__panel">
          <div className="cp__section">
            <h2>Contact</h2>
            <dl className="cp__details">
              <div>
                <dt>Mobile number</dt>
                <dd>+254 712 345 678</dd>
              </div>
              <div>
                <dt>Email</dt>
                <dd>{email}</dd>
              </div>
            </dl>
          </div>

          <div className="cp__actions">
            <a className="button button--secondary" href="/profile/phone-change">
              Change mobile number
            </a>
            <a className="cp__link" href="/notifications">
              Notification preferences
            </a>
          </div>
        </section>

        <div className="cp__actions">
          <a className="cp__link" href="/dashboard">
            Back to dashboard
          </a>
        </div>
      </div>
    </main>
  );
}
