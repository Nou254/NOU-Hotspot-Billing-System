/**
 * Alert — shared component.
 * Specification: docs/design-system/components.md
 */

import { cn } from '../../lib/cn';

interface AlertProps {
  variant?: 'info' | 'warning' | 'danger' | 'success';
  title?: string;
  children?: React.ReactNode;
  className?: string;
}

export function Alert({
  variant = 'info',
  title,
  children,
  className,
}: AlertProps) {
  const variantClass = cn(
    'alert',
    variant === 'info' && 'alert--info',
    variant === 'warning' && 'alert--warning',
    variant === 'danger' && 'alert--danger',
    variant === 'success' && 'alert--success',
    className,
  );

  return (
    <div className={variantClass} role="alert">
      {title ? <p className="alert__title">{title}</p> : null}
      {children ? <div className="alert__body">{children}</div> : null}
    </div>
  );
}
