/**
 * DropdownMenu — shared component.
 *
 * Uses the native details/summary disclosure so it is keyboard operable and
 * works without JavaScript. Each item is a link or button supplied by the
 * caller; the summary is the accessible name of the menu.
 */

import { cn } from '../../lib/cn';

export interface DropdownItem {
  label: string;
  href?: string;
  onSelect?: () => void;
  danger?: boolean;
}

export function DropdownMenu({
  label,
  items,
  className,
}: {
  label: string;
  items: DropdownItem[];
  className?: string;
}) {
  return (
    <details className={cn('nou-dropdown', className)}>
      <summary className="btn btn--ghost btn--sm">{label}</summary>
      <div className="nou-dropdown__menu" role="menu">
        {items.map((item) =>
          item.href ? (
            <a
              key={item.label}
              role="menuitem"
              className={cn(
                'nou-dropdown__item',
                item.danger && 'nou-dropdown__item--danger',
              )}
              href={item.href}
            >
              {item.label}
            </a>
          ) : (
            <button
              key={item.label}
              type="button"
              role="menuitem"
              className={cn(
                'nou-dropdown__item',
                item.danger && 'nou-dropdown__item--danger',
              )}
              onClick={item.onSelect}
            >
              {item.label}
            </button>
          ),
        )}
      </div>
    </details>
  );
}
