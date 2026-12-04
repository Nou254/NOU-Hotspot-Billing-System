/**
 * Card — shared component.
 * Specification: docs/design-system/components.md
 */

import { cn } from '../../lib/cn';

interface CardProps {
  children?: React.ReactNode;
  className?: string;
  href?: string;
}

export function Card({ children, className, href }: CardProps) {
  const classNames = cn('card', className);

  if (href) {
    return (
      <a className={classNames} href={href}>
        {children}
      </a>
    );
  }

  return <div className={classNames}>{children}</div>;
}
