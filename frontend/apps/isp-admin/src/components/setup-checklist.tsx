/**
 * setup-checklist — application-specific component.
 *
 * The onboarding checklist. Each item states whether it is done in text, so the
 * tick is decorative rather than the only signal.
 */

export function SetupChecklist({
  items,
}: {
  items: { id: string; label: string; hint: string; done: boolean }[];
}) {
  return (
    <ul className="setup-list">
      {items.map((item) => (
        <li className={`setup-list__item${item.done ? " setup-list__item--done" : ""}`} key={item.id}>
          <span className="setup-list__check" aria-hidden="true">{item.done ? "✓" : ""}</span>
          <span className="setup-list__text">
            <span className="setup-list__label">{item.label}</span>
            <span className="setup-list__hint">{item.done ? `Done — ${item.hint}` : item.hint}</span>
          </span>
        </li>
      ))}
    </ul>
  );
}
