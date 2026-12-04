/**
 * enforcement-queue — application-specific component.
 *
 * Tenants currently behind on platform billing. Running enforcement is a
 * deliberate action, not an automatic side effect of viewing the page.
 */

export function EnforcementQueue({
  tenants,
  onRun,
}: {
  tenants: { tenant_id: string; name: string; overdue_minor: number }[];
  onRun?: () => void;
}) {
  return (
    <section className="card">
      <h2 className="card__title">Enforcement queue</h2>
      {tenants.length === 0 ? (
        <p className="card__desc">No tenants are currently overdue.</p>
      ) : (
        <ul className="setup-list">
          {tenants.map((tenant) => (
            <li className="setup-list__item" key={tenant.tenant_id}>
              <span className="setup-list__text">
                <span className="setup-list__label">{tenant.name}</span>
                <span className="setup-list__hint">KSh {(tenant.overdue_minor / 100).toLocaleString("en-KE")} overdue</span>
              </span>
            </li>
          ))}
        </ul>
      )}
      {onRun ? (
        <div className="app-form__actions">
          <button className="btn btn--danger" type="button" onClick={onRun} disabled={tenants.length === 0}>
            Run enforcement
          </button>
        </div>
      ) : null}
    </section>
  );
}
