/**
 * PhoneInput — shared component.
 *
 * A tel input with a Kenyan default, autocomplete and a hint describing the
 * expected format. Normalisation belongs to the API, not the browser.
 */

import { useId } from 'react';
import { cn } from '../../lib/cn';

export interface PhoneInputProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label?: string;
  hint?: string;
  error?: string;
}

export function PhoneInput({
  label = 'Phone number',
  hint,
  error,
  className,
  id,
  ...props
}: PhoneInputProps) {
  const generated = useId();
  const inputId = id ?? generated;
  return (
    <div className={cn('app-form__group', className)}>
      <label className="app-form__label" htmlFor={inputId}>
        {label}
      </label>
      <input
        id={inputId}
        type="tel"
        inputMode="tel"
        autoComplete="tel"
        placeholder="+254 7XX XXX XXX"
        className={cn('app-form__field', error && 'app-form__field--error')}
        aria-invalid={error ? 'true' : undefined}
        {...props}
      />
      {error ? (
        <p className="app-form__hint" role="alert">
          {error}
        </p>
      ) : hint ? (
        <p className="app-form__hint">{hint}</p>
      ) : null}
    </div>
  );
}
