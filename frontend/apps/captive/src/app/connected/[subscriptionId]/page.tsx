/** C6 — Connected
 *  Route: /portal/connected/:subscriptionId
 *  Application: captive
 *  Specification: docs/chapters/17-the-captive-portal.md
 *
 *  Confirms the subscriber is connected and hands them "Start browsing".
 *  On revisit with the same subscription it renders the C8 session-status
 *  view (read-only: time and data remaining, speed) instead of the form.
 */ export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ subscriptionId: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { subscriptionId } = await params;
  const sp = await searchParams;

  let session: { status: string; expiresAt: string; dataUsed: string; speed: string; error?: string } | null = null;

  try {
    const res = await fetch(
      `${process.env.NEXT_PUBLIC_API_URL ?? '/v1'}/v1/tenant/session/${subscriptionId}`,
      { headers: { 'x-tenant-slug': (sp.tenant as string) ?? 'demo' } },
    );
    if (res.ok) {
      const data = (await res.json()) as {
        status: string;
        expiresAt: string;
        dataUsed: string;
        speed: string;
        error?: string;
      };
      session = data;
    } else {
      const data = (await res.json()) as { detail?: string };
      session = null;
    }
  } catch {
    session = null;
  }

  const now = new Date();
  const expiry = session?.expiresAt ? new Date(session.expiresAt) : null;
  const lapsed = expiry && now > expiry;

  return (
    <main data-screen="C6">
      {session && session.status !== 'active' ? (
        // ── C8: read-only session status on revisit ────────────────────
        <div className="c8">
          <span className="c8__icon" aria-hidden="true">●</span>
          <p className="c8__lead">
            {session.error
              ? `Your session could not be verified (${session.error}).`
              : 'You are still connected.'}
          </p>
          <dl className="c8__meta">
            <div>
              <dt>Status</dt>
              <dd>{session.status}</dd>
            </div>
            <div>
              <dt>Expires</dt>
              <dd>{expiry ? expiry.toLocaleDateString('en-KE') : '—'}</dd>
            </div>
            <div>
              <dt>Data used</dt>
              <dd>{session.dataUsed ?? '—'}</dd>
            </div>
            <div>
              <dt>Speed</dt>
              <dd>{session.speed ?? '—'}</dd>
            </div>
          </dl>
          {session.status !== 'active' && (
            <a className="c8__renew" href="https://my.nouhb.ke">
              Manage my account
            </a>
          )}
        </div>
      ) : lapsed ? (
        // Expired but the MAC cookie is still valid — show the expiry message.
        <div className="c8">
          <span className="c8__icon" aria-hidden="true">○</span>
          <p className="c8__lead">Your session has expired</p>
          <p className="c8__detail">
            This subscription ended on {expiry?.toLocaleDateString('en-KE') ?? '—'}.
            Contact your ISP to renew.
          </p>
          <a className="c8__renew" href="https://my.nouhb.ke">
            Renew
          </a>
        </div>
      ) : (
        // ── C6: connected confirm ─────────────────────────────────────
        <div className="c6">
          <div className="c6__badge" aria-live="polite">
            <span className="c6__badge-dot" />
            <span className="c6__badge-text">Connected</span>
          </div>

          <h1 className="c6__title">You’re online</h1>

          <p className="c6__sub">
            Your subscription is active. Everything you send and receive is
            paid for through this session.
          </p>

          <div className="c6__meta">
            <p>
              <span className="c6__meta-label">Expires</span>
              <span className="c6__meta-value">
                {expiry ? expiry.toLocaleDateString('en-KE') : '—'}
              </span>
            </p>
            <p>
              <span className="c6__meta-label">Data used</span>
              <span className="c6__meta-value">{session?.dataUsed ?? '—'}</span>
            </p>
            <p>
              <span className="c6__meta-label">Speed</span>
              <span className="c6__meta-value">{session?.speed ?? '—'}</span>
            </p>
          </div>

          <div className="c6__actions">
            <a className="c6__action c6__action--primary" href="/portal">
              Buy another plan
            </a>
            <button className="c6__action c6__action--secondary" id="start-browsing">
              Start browsing
            </button>
          </div>

          <p className="c6__foot">
            <a href="https://my.nouhb.ke">Manage my account</a>
          </p>
        </div>
      )}

      <script
        dangerouslySetInnerHTML={{
          __html: `document.getElementById('start-browsing')?.click();`,
        }}
      />
    </main>
  );
}
