/**
 * Tooltip — shared component.
 *
 * A CSS-driven hint attached to its trigger. The trigger always carries a
 * visible label or an accessible name, and the tooltip content is supplementary.
 */

import { useId } from 'react';
import { cn } from '../../lib/cn';

export function Tooltip({
  label,
  children,
  className,
}: {
  label: string;
  children: React.ReactNode;
  className?: string;
}) {
  const id = useId();
  return (
    <span className={cn('nou-tooltip', className)} aria-describedby={id}>
      {children}
      <span className="nou-tooltip__content" role="tooltip" id={id}>
        {label}
      </span>
    </span>
  );
}
