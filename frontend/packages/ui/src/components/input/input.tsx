/**
 * Input — shared component.
 * Specification: docs/design-system/components.md
 */

import { cn } from '../../lib/cn';

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  hint?: string;
}

export function Input({
  label,
  error,
  hint,
  className,
  id,
  ...props
}: InputProps) {
  const inputId = id ?? label?.toLowerCase().replace(/\s+/g, '-');

  return (
    <div className={cn('app-form__group', className)}>
      {label ? (
        <label className="app-form__label" htmlFor={inputId}>
          {label}
        </label>
      ) : null}
      <input
        className={cn(
          'app-form__field',
          error && 'app-form__field--error',
          className,
        )}
        id={inputId}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={error ? `${inputId}-error` : hint ? `${inputId}-hint` : undefined}
        {...props}
      />
      {error ? (
        <p className="app-form__hint" id={`${inputId}-error`} role="alert">
          {error}
        </p>
      ) : null}
      {hint && !error ? (
        <p className="app-form__hint" id={`${inputId}-hint`}>
          {hint}
        </p>
      ) : null}
    </div>
  );
}
