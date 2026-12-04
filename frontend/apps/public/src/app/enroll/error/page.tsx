/**
 * Public: enrollment error.
 * Route: /enroll/error
 * Application: public
 *
 * Shown when tenant onboarding encounters an error.
 */

import Link from 'next/link';

export default function Page() {
  return (
    <main data-screen="P2-error">
      <div className="auth" style={{ maxWidth: 420, margin: 'var(--space-5) auto' }}>
        <header className="auth__header">
          <p className="auth__kicker">N.O.U. Hotspot</p>
          <h1 className="auth__title">Onboarding error</h1>
          <p className="auth__desc">
            We could not complete your ISP account setup.
          </p>
        </header>

        <div className="card" style={{ marginTop: 'var(--space-4)' }}>
          <p style={{ color: 'var(--color-text-secondary)' }}>
            Please check the details you entered and try again. If the problem
            persists, contact support.
          </p>

          <div style={{ marginTop: 'var(--space-4)', display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            <Link href="/signup" className="btn btn--primary">
              Try again
            </Link>
            <Link href="/support" className="btn btn--ghost">
              Contact support
            </Link>
            <Link href="/" className="btn btn--ghost">
              Back to homepage
            </Link>
          </div>
        </div>

        <p className="auth__foot" style={{ marginTop: 'var(--space-5)' }}>
          Already have an account?{' '}
          <Link href="/login">Sign in</Link>
        </p>
      </div>
    </main>
  );
}

