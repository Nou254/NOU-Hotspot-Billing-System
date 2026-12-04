/**
 * FileUpload — shared component.
 *
 * A labelled file input with an optional accepted-type hint and selected-file
 * summary. Validation messages are owned by the form, not by this control.
 */

'use client';

import { useId, useState } from 'react';
import { cn } from '../../lib/cn';

export interface FileUploadProps {
  label: string;
  accept?: string;
  multiple?: boolean;
  hint?: string;
  error?: string;
  onChange?: (files: FileList | null) => void;
  className?: string;
}

export function FileUpload({
  label,
  accept,
  multiple,
  hint,
  error,
  onChange,
  className,
}: FileUploadProps) {
  const id = useId();
  const [count, setCount] = useState(0);
  return (
    <div className={cn('app-form__group', className)}>
      <label className="app-form__label" htmlFor={id}>
        {label}
      </label>
      <input
        id={id}
        className={cn('app-form__field', error && 'app-form__field--error')}
        type="file"
        accept={accept}
        multiple={multiple}
        aria-invalid={error ? 'true' : undefined}
        onChange={(event) => {
          setCount(event.target.files?.length ?? 0);
          onChange?.(event.target.files);
        }}
      />
      {error ? (
        <p className="app-form__hint" role="alert">
          {error}
        </p>
      ) : hint ? (
        <p className="app-form__hint">{hint}</p>
      ) : null}
      {count > 0 ? (
        <p className="app-form__hint" role="status">
          {count} file{count === 1 ? '' : 's'} selected
        </p>
      ) : null}
    </div>
  );
}
