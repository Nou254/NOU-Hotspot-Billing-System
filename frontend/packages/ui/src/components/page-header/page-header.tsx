/**
 * PageHeader — shared page furniture.
 *
 * The ruled heading used by screens that compose their own content instead of
 * using DataView. Keeping it here means the title rhythm is identical.
 */

export function PageHeader({
  kicker,
  title,
  description,
  actions,
}: {
  kicker?: string;
  title: string;
  description?: string;
  actions?: React.ReactNode;
}) {
  return (
    <header className="app-shell__content-header">
      {kicker ? <p className="app-shell__kicker">{kicker}</p> : null}
      <h1 className="app-shell__title">{title}</h1>
      {description ? <p className="app-shell__desc">{description}</p> : null}
      {actions ? <div className="app-form__actions">{actions}</div> : null}
    </header>
  );
}
