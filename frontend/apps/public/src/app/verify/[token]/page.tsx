/**
 * Public: email verification.
 * Route: /verify/[token]
 * Application: public
 *
 * Confirm an email address using a verification token.
 */

import { notFound } from 'next/navigation';
import Link from 'next/link';

interface PageProps {
  params: Promise<{ token: string }>;
}

export default async function Page({ params }: PageProps) {
  const { token } = await params;

  if (!token || token.length < 10) {
    notFound();
  }

  // In a real implementation, verify the token against the database.
  // For now, show a placeholder that indicates the flow exists.
  return (
    <main data-screen="P2-verify">
      <div className="auth" style={{ maxWidth: 420, margin: 'var(--space-5) auto' }}>
        <header className="auth__header">
          <p className="auth__kicker">N.O.U. Hotspot</p>
          <h1 className="auth__title">Verify your email</h1>
          <p className="auth__desc">
            Confirm your email address to complete your account setup.
          </p>
        </header>

        <div className="card" style={{ marginTop: 'var(--space-4)' }}>
          <p style={{ color: 'var(--color-text-secondary)' }}>
            This screen confirms your email address when you click the link sent
            during signup. If the link expired, request a new one.
          </p>

          <div style={{ marginTop: 'var(--space-4)', display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            <Link href="/login" className="btn btn--primary">
              Back to sign in
            </Link>
            <Link href="/signup" className="btn btn--ghost">
              Create a new account
            </Link>
          </div>
        </div>
      </div>
    </main>
  );
}

