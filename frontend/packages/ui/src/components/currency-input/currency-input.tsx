/**
 * CurrencyInput — shared component.
 *
 * Collects an amount in major units and reports the exact integer minor units,
 * avoiding floating-point arithmetic in callers. The input is numeric with a
 * currency prefix and the validated range is exposed to assistive technology.
 */

'use client';

import { useId } from 'react';
import { cn } from '../../lib/cn';

export interface CurrencyInputProps {
  label: string;
  amountMinor: number;
  onAmountMinorChange: (amountMinor: number) => void;
  currency?: string;
  minMinor?: number;
  maxMinor?: number;
  hint?: string;
  error?: string;
  disabled?: boolean;
  className?: string;
}

export function CurrencyInput({
  label,
  amountMinor,
  onAmountMinorChange,
  currency = 'KES',
  minMinor = 0,
  maxMinor,
  hint,
  error,
  disabled,
  className,
}: CurrencyInputProps) {
  const id = useId();
  return (
    <div className={cn('app-form__group', className)}>
      <label className="app-form__label" htmlFor={id}>
        {label}
      </label>
      <div className="nou-field-prefix">
        <span aria-hidden="true">{currency}</span>
        <input
          id={id}
          className={cn('app-form__field', error && 'app-form__field--error')}
          type="number"
          inputMode="decimal"
          min={minMinor / 100}
          max={maxMinor === undefined ? undefined : maxMinor / 100}
          step="0.01"
          value={Number.isFinite(amountMinor) ? amountMinor / 100 : 0}
          disabled={disabled}
          aria-invalid={error ? 'true' : undefined}
          onChange={(event) => {
            const major = Number(event.target.value);
            onAmountMinorChange(
              Number.isFinite(major) ? Math.round(major * 100) : 0,
            );
          }}
        />
      </div>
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
