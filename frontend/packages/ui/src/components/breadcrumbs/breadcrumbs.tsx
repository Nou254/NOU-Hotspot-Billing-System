/**
 * Breadcrumbs — shared component.
 *
 * The last item is the current page and is not a link. The nav element gives
 * the trail a landmark and the separator is hidden from assistive technology.
 */

import { cn } from '../../lib/cn';

export interface BreadcrumbItem {
  label: string;
  href?: string;
}

export function Breadcrumbs({
  items,
  className,
}: {
  items: BreadcrumbItem[];
  className?: string;
}) {
  return (
    <nav className={cn('breadcrumb', className)} aria-label="Breadcrumb">
      {items.map((item, index) => {
        const last = index === items.length - 1;
        return (
          <span key={`${item.label}-${index}`} className="nou-breadcrumb__item">
            {item.href && !last ? (
              <a href={item.href}>{item.label}</a>
            ) : (
              <span aria-current={last ? 'page' : undefined}>{item.label}</span>
            )}
            {!last ? (
              <span className="breadcrumb__sep" aria-hidden="true">
                /
              </span>
            ) : null}
          </span>
        );
      })}
    </nav>
  );
}
