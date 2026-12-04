/**
 * Spinner — shared component.
 *
 * An indeterminate progress indicator. The visible label is optional, but the
 * element always exposes a status role and an accessible name.
 */

import { cn } from '../../lib/cn';

export function Spinner({
  label = 'Loading',
  className,
}: {
  label?: string;
  className?: string;
}) {
  return (
    <span className={cn('nou-spinner', className)} role="status" aria-label={label}>
      <span className="nou-spinner__circle" aria-hidden="true" />
      <span className="nou-spinner__label">{label}</span>
    </span>
  );
}
