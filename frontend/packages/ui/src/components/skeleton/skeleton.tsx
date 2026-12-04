/**
 * Skeleton — shared component.
 *
 * A decorative loading placeholder. It is hidden from assistive technology;
 * the surrounding region should announce its own loading state.
 */

import { cn } from '../../lib/cn';

export function Skeleton({
  className,
  width,
  height,
}: {
  className?: string;
  width?: string;
  height?: string;
}) {
  return (
    <span
      className={cn('nou-skeleton', className)}
      style={{ width, height }}
      aria-hidden="true"
    />
  );
}
