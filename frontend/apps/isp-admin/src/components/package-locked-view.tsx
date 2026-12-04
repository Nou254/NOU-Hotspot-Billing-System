/**
 * package-locked-view — application-specific component.
 *
 * Explains that a published package version cannot be edited in place and
 * offers the supported path: publish a new version.
 */

export function PackageLockedView({
  packageName,
  onCreateVersion,
}: {
  packageName: string;
  onCreateVersion: () => void;
}) {
  return (
    <section className="card">
      <h2 className="card__title">{packageName} is locked</h2>
      <p className="card__desc">
        This version has purchases and cannot be changed. Existing subscribers
        keep the terms they bought; publishing a new version affects new sales.
      </p>
      <div className="app-form__actions">
        <button className="btn btn--primary" type="button" onClick={onCreateVersion}>
          Create new version
        </button>
      </div>
    </section>
  );
}
