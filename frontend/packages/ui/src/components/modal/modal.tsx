/**
 * Modal — shared component.
 *
 * A controlled dialog rendered over a backdrop. It is labelled by its title
 * and closes when the backdrop or its close button is used.
 */

'use client';

import { cn } from '../../lib/cn';

export function Modal({
  open,
  title,
  onClose,
  children,
  footer,
  className,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  footer?: React.ReactNode;
  className?: string;
}) {
  if (!open) return null;
  return (
    <div className="nou-overlay" role="presentation" onClick={onClose}>
      <div
        className={cn('nou-modal', className)}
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
            aria-label="Close dialog"
          >
            ✕
          </button>
        </header>
        <div className="nou-modal__body">{children}</div>
        {footer ? <footer className="nou-drawer__foot">{footer}</footer> : null}
      </div>
    </div>
  );
}
