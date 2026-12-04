/**
 * mandate-panel — application-specific component.
 *
 * Shows the direct-debit mandate used for automatic renewal and lets the
 * subscriber revoke it.
 */

export function MandatePanel({
  status,
  provider,
  reference,
  onRevoke,
}: {
  status: string;
  provider: string;
  reference: string;
  onRevoke?: () => void;
}) {
  return (
    <section className="cp__panel">
      <h2 className="cp__title">Automatic renewal</h2>
      <p className="cp__method-detail">
        {provider} · {reference}
      </p>
      <p className={`cp__method-status cp__method-status--${status === "active" ? "active" : "cancelled"}`}>
        {status === "active" ? "Active mandate" : "Mandate cancelled"}
      </p>
      {status === "active" && onRevoke ? (
        <div className="cp__actions">
          <button type="button" className="button button--secondary" onClick={onRevoke}>
            Revoke mandate
          </button>
        </div>
      ) : null}
    </section>
  );
}
