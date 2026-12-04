/**
 * DatePicker — shared component.
 *
 * A native date input with ISO value, label and validation messaging. The
 * browser supplies the locale-aware picker and full keyboard support.
 */

import { useId } from 'react';
import { cn } from '../../lib/cn';

export interface DatePickerProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label: string;
  hint?: string;
  error?: string;
}

export function DatePicker({
  label,
  hint,
  error,
  className,
  id,
  ...props
}: DatePickerProps) {
  const generated = useId();
  const inputId = id ?? generated;
  const detailId = `${inputId}-detail`;
  return (
    <div className={cn('app-form__group', className)}>
      <label className="app-form__label" htmlFor={inputId}>
        {label}
      </label>
      <input
        id={inputId}
        type="date"
        className={cn('app-form__field', error && 'app-form__field--error')}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={hint || error ? detailId : undefined}
        {...props}
      />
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
