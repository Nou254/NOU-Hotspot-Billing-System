/**
 * OtpInput — shared component.
 *
 * A single labelled one-time-code field with numeric keyboard hints. Using one
 * input (rather than separate boxes) keeps paste, autofill and screen-reader
 * behaviour correct.
 */

import { useId } from 'react';
import { cn } from '../../lib/cn';

export function OtpInput({
  value,
  onChange,
  length = 6,
  label = 'One-time code',
  error,
  disabled,
  className,
}: {
  value: string;
  onChange: (value: string) => void;
  length?: number;
  label?: string;
  error?: string;
  disabled?: boolean;
  className?: string;
}) {
  const id = useId();
  return (
    <div className={cn('app-form__group', className)}>
      <label className="app-form__label" htmlFor={id}>
        {label}
      </label>
      <input
        id={id}
        className={cn('app-form__field nou-otp', error && 'app-form__field--error')}
        value={value}
        onChange={(event) =>
          onChange(event.target.value.replace(/\D/g, '').slice(0, length))
        }
        inputMode="numeric"
        autoComplete="one-time-code"
        pattern="[0-9]*"
        maxLength={length}
        disabled={disabled}
        aria-invalid={error ? 'true' : undefined}
        placeholder={'0'.repeat(length)}
      />
      {error ? (
        <p className="app-form__hint" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
