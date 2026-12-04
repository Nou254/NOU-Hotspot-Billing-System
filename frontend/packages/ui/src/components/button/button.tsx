/**
 * Button — shared component.
 * Specification: docs/design-system/components.md
 */

import { cn } from '../../lib/cn';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'ghost' | 'danger';
  size?: 'sm' | 'md';
  loading?: boolean;
  href?: string;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  className,
  disabled,
  href,
  children,
  ...props
}: ButtonProps) {
  const classNames = cn(
    'btn',
    variant === 'primary' && 'btn--primary',
    variant === 'ghost' && 'btn--ghost',
    variant === 'danger' && 'btn--danger',
    size === 'sm' && 'btn--sm',
    loading && 'aria-busy="true"',
    className,
  );

  if (href) {
    return (
      <a
        className={classNames}
        href={href}
        {...(props as React.AnchorHTMLAttributes<HTMLAnchorElement>)}
      >
        {children}
      </a>
    );
  }

  return (
    <button
      className={classNames}
      disabled={disabled || loading}
      {...props}
    >
      {children}
    </button>
  );
}
