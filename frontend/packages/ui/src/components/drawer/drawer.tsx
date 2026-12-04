/**
 * Drawer — shared component.
 *
 * A controlled side panel over a backdrop. The panel is labelled by its title
 * and closes when the backdrop or its close button is used.
 */

'use client';

import { cn } from '../../lib/cn';

export interface DrawerProps {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  footer?: React.ReactNode;
  side?: 'left' | 'right';
  className?: string;
}

export function Drawer({
  open,
  title,
  onClose,
  children,
  footer,
  side = 'right',
  className,
}: DrawerProps) {
  if (!open) return null;
  return (
    <div className="nou-overlay" role="presentation" onClick={onClose}>
      <aside
        className={cn('nou-drawer', `nou-drawer--${side}`, className)}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(event) => event.stopPropagation()}
      >
        <header className="nou-drawer__head">
          <h2 className="card__title">{title}</h2>
          <button
            type="button"
            className="btn btn--ghost btn--sm"
            onClick={onClose}
            aria-label="Close panel"
          >
            ✕
          </button>
        </header>
        <div className="nou-drawer__body">{children}</div>
        {footer ? <footer className="nou-drawer__foot">{footer}</footer> : null}
      </aside>
    </div>
  );
}
