/** Connected — captive-portal component.
 *  Renders the C6 confirmation screen (the same block the C8 state reuses
 *  with session details). Shows the Connected badge, the subscription
 *  expiry, data used and speed, and a "Start browsing" action that the root
 *  page triggers programmatically.
 */ export function Connected({
  expiresAt,
  dataUsed = '—',
  speed = '—',
  onBack = '/portal',
}: {
  expiresAt: string;
  dataUsed?: string;
  speed?: string;
  onBack?: string;
}) {
  const expiry = new Date(expiresAt);

  return (
    <div className="c6">
      <div className="c6__badge" aria-live="polite">
        <span className="c6__badge-dot" />
        <span className="c6__badge-text">Connected</span>
      </div>

      <h1 className="c6__title">You’re online</h1>

      <p className="c6__sub">
        Your subscription is active. Everything you send and receive is paid
        for through this session.
      </p>

      <div className="c6__meta">
        <p>
          <span className="c6__meta-label">Expires</span>
          <span className="c6__meta-value">{expiry.toLocaleDateString('en-KE')}</span>
        </p>
        <p>
          <span className="c6__meta-label">Data used</span>
          <span className="c6__meta-value">{dataUsed}</span>
        </p>
        <p>
          <span className="c6__meta-label">Speed</span>
          <span className="c6__meta-value">{speed}</span>
        </p>
      </div>

      <div className="c6__actions">
        <a className="c6__action c6__action--primary" href={onBack}>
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
  );
}
