/**
 * Radio — shared component.
 *
 * A radio group rendered from options with a fieldset and legend so the group
 * has an accessible name. Validation is announced when present.
 */

'use client';

import { useId } from 'react';
import { cn } from '../../lib/cn';

export function Radio({
  legend,
  name,
  options,
  value,
  onChange,
  error,
  className,
}: {
  legend: string;
  name: string;
  options: { value: string; label: string; hint?: string }[];
  value: string;
  onChange: (value: string) => void;
  error?: string;
  className?: string;
}) {
  const group = useId();
  return (
    <fieldset
      className={cn('nou-radio', className)}
      aria-invalid={error ? 'true' : undefined}
    >
      <legend className="app-form__label">{legend}</legend>
      {options.map((option) => {
        const id = `${group}-${option.value}`;
        return (
          <label key={option.value} className="nou-checkbox__label" htmlFor={id}>
            <input
              id={id}
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
            />
            <span>
              {option.label}
              {option.hint ? (
                <span className="app-form__hint">{option.hint}</span>
              ) : null}
            </span>
          </label>
        );
      })}
      {error ? (
        <p className="app-form__hint" role="alert">
          {error}
        </p>
      ) : null}
    </fieldset>
  );
}
