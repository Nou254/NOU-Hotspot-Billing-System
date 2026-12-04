/**
 * Checkbox — shared component.
 *
 * A native checkbox keeps keyboard and form semantics; the label and hint are
 * associated through ids, and the error is announced with role="alert".
 */

'use client';

import { useId } from 'react';
import { cn } from '../../lib/cn';

export interface CheckboxProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label: string;
  hint?: string;
  error?: string;
}

export function Checkbox({
  label,
  hint,
  error,
  className,
  id,
  ...props
}: CheckboxProps) {
  const generated = useId();
  const inputId = id ?? generated;
  const detailId = `${inputId}-detail`;

  return (
    <div className={cn('nou-checkbox', className)}>
      <label className="nou-checkbox__label" htmlFor={inputId}>
        <input
          id={inputId}
          type="checkbox"
          className="nou-checkbox__input"
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={hint || error ? detailId : undefined}
          {...props}
        />
        <span>{label}</span>
      </label>
      {error ? (
        <p className="app-form__hint" id={detailId} role="alert">
          {error}
        </p>
      ) : hint ? (
        <p className="app-form__hint" id={detailId}>
          {hint}
        </p>
      ) : null}
    </div>
  );
}
