/**
 * impersonation-banner — application-specific component.
 *
 * A persistent reminder that the console is operating inside a tenant support
 * session. It names the tenant and offers a clear exit.
 */

export function ImpersonationBanner({
  tenantName,
  expiresAt,
  onExit,
}: {
  tenantName: string;
  expiresAt: string;
  onExit: () => void;
}) {
  return (
    <section className="enforcement-banner enforcement-banner--provisioning" role="status">
      <div className="enforcement-banner__detail">
        <p className="enforcement-banner__title">Support session: {tenantName}</p>
        <p>This session ends at {new Date(expiresAt).toLocaleString("en-KE")} and is audited.</p>
      </div>
      <div className="enforcement-banner__actions">
        <button className="btn btn--ghost" type="button" onClick={onExit}>Exit support session</button>
      </div>
    </section>
  );
}
