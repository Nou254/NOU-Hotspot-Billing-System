/**
 * Toggle — shared component.
 *
 * A switch with a visible label and an optional description. It uses a native
 * checkbox with role="switch" so Space and Enter work as expected.
 */

import { useId } from 'react';
import { cn } from '../../lib/cn';

export function Toggle({
  label,
  description,
  checked,
  onChange,
  disabled,
  className,
}: {
  label: string;
  description?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
  className?: string;
}) {
  const id = useId();
  return (
    <div className={cn('nou-toggle', className)}>
      <span>
        <label className="app-form__label" htmlFor={id}>
          {label}
        </label>
        {description ? (
          <span className="app-form__hint">{description}</span>
        ) : null}
      </span>
      <input
        id={id}
        type="checkbox"
        role="switch"
        className="nou-toggle__input"
        checked={checked}
        disabled={disabled}
        onChange={(event) => onChange(event.target.checked)}
      />
    </div>
  );
}
