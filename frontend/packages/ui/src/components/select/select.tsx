/**
 * Select — shared component.
 * Specification: docs/design-system/components.md
 */

import { cn } from '../../lib/cn';

interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  error?: string;
  options: { value: string; label: string }[];
}

export function Select({
  label,
  error,
  options,
  className,
  id,
  ...props
}: SelectProps) {
  const selectId = id ?? label?.toLowerCase().replace(/\\s+/g, '-');

  return (
    <div className={cn('app-form__group', className)}>
      {label ? (
        <label className="app-form__label" htmlFor={selectId}>
          {label}
        </label>
      ) : null}
      <select
        className={cn(
          'app-form__field',
          error && 'app-form__field--error',
          className,
        )}
        id={selectId}
        aria-invalid={error ? 'true' : undefined}
        {...props}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {error ? (
        <p className="app-form__hint" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
