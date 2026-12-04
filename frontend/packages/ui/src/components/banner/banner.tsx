/**
 * Banner — shared component.
 *
 * A page-level announcement. Banners are never the only place a state is
 * communicated: the underlying data remains visible in the page body.
 */

import { cn } from '../../lib/cn';
import { Icon } from '../icon';

const ICONS = {
  info: 'info',
  success: 'check',
  warning: 'warning',
  danger: 'warning',
} as const;

export interface BannerProps {
  variant?: keyof typeof ICONS;
  title: string;
  children?: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}

export function Banner({
  variant = 'info',
  title,
  children,
  action,
  className,
}: BannerProps) {
  return (
    <section
      className={cn('nou-banner', `nou-banner--${variant}`, className)}
      role={variant === 'danger' ? 'alert' : 'status'}
    >
      <Icon name={ICONS[variant]} size={20} />
      <div className="nou-banner__body">
        <p className="nou-banner__title">{title}</p>
        {children ? <div className="nou-banner__text">{children}</div> : null}
      </div>
      {action ? <div className="nou-banner__action">{action}</div> : null}
    </section>
  );
}
