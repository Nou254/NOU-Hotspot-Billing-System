/**
 * ResourceForm — a client form for a single API resource.
 *
 * The screen supplies the fields; this component owns submitting, server error
 * presentation and the success state. Currency fields collect major units from
 * the operator and submit exact integer minor units.
 */

'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { ApiError, apiFetch } from '../../lib/api';

export type FormField = {
  name: string;
  label: string;
  type?: 'text' | 'email' | 'tel' | 'number' | 'date' | 'password' | 'textarea' | 'select' | 'currency' | 'checkbox';
  required?: boolean;
  placeholder?: string;
  hint?: string;
  options?: { value: string; label: string }[];
  defaultValue?: string | number | boolean;
  min?: number;
  max?: number;
  step?: number;
};

export interface ResourceFormProps {
  title: string;
  description?: string;
  endpoint: string;
  method?: 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  fields: FormField[];
  submitLabel?: string;
  successMessage?: string;
  redirectTo?: string;
  initialValues?: Record<string, unknown>;
  children?: React.ReactNode;
}

function initialFor(field: FormField, values: Record<string, unknown>): string | boolean {
  const value = values[field.name];
  if (field.type === 'checkbox') return Boolean(value ?? field.defaultValue ?? false);
  if (value !== undefined && value !== null) return String(value);
  if (field.type === 'currency' && typeof field.defaultValue === 'number') {
    return String(field.defaultValue / 100);
  }
  return field.defaultValue === undefined ? '' : String(field.defaultValue);
}

export function ResourceForm({
  title,
  description,
  endpoint,
  method = 'POST',
  fields,
  submitLabel = 'Save',
  successMessage = 'Saved.',
  redirectTo,
  initialValues = {},
  children,
}: ResourceFormProps) {
  const router = useRouter();
  const [values, setValues] = useState<Record<string, string | boolean>>(() =>
    Object.fromEntries(fields.map((field) => [field.name, initialFor(field, initialValues)])),
  );
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    setSubmitting(true);

    const body: Record<string, unknown> = {};
    for (const field of fields) {
      const value = values[field.name];
      if (field.type === 'checkbox') {
        body[field.name] = Boolean(value);
      } else if (field.type === 'currency') {
        body[field.name] = Math.round(Number(value || 0) * 100);
      } else if (field.type === 'number') {
        body[field.name] = value === '' ? null : Number(value);
      } else {
        body[field.name] = value === '' ? null : value;
      }
    }

    try {
      await apiFetch<unknown>(`/v1/${endpoint.replace(/^\/+/, '')}`, {
        method,
        body: JSON.stringify(body),
      });
      setSuccess(successMessage);
      if (redirectTo) {
        router.push(redirectTo);
        router.refresh();
      } else {
        router.refresh();
      }
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not reach the service. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form className="card app-form" onSubmit={submit}>
      <h2 className="card__title">{title}</h2>
      {description ? <p className="card__desc">{description}</p> : null}

      {error ? <p className="form-error" role="alert">{error}</p> : null}
      {success ? <p className="app-form__hint" role="status">{success}</p> : null}

      {fields.map((field) => {
        const id = `field-${field.name}`;
        if (field.type === 'checkbox') {
          return (
            <div className="app-form__check" key={field.name}>
              <input
                id={id}
                type="checkbox"
                checked={Boolean(values[field.name])}
                onChange={(event) =>
                  setValues((current) => ({ ...current, [field.name]: event.target.checked }))
                }
              />
              <label htmlFor={id}>{field.label}</label>
              {field.hint ? <p className="app-form__hint">{field.hint}</p> : null}
            </div>
          );
        }
        return (
          <div className="app-form__group" key={field.name}>
            <label className="app-form__label" htmlFor={id}>{field.label}</label>
            {field.type === 'textarea' ? (
              <textarea
                id={id}
                className="app-form__field"
                required={field.required}
                placeholder={field.placeholder}
                value={String(values[field.name] ?? '')}
                onChange={(event) =>
                  setValues((current) => ({ ...current, [field.name]: event.target.value }))
                }
              />
            ) : field.type === 'select' ? (
              <select
                id={id}
                className="app-form__field"
                required={field.required}
                value={String(values[field.name] ?? '')}
                onChange={(event) =>
                  setValues((current) => ({ ...current, [field.name]: event.target.value }))
                }
              >
                <option value="">Choose…</option>
                {(field.options ?? []).map((option) => (
                  <option key={option.value} value={option.value}>{option.label}</option>
                ))}
              </select>
            ) : (
              <input
                id={id}
                className="app-form__field"
                type={field.type === 'currency' ? 'number' : field.type ?? 'text'}
                required={field.required}
                placeholder={field.placeholder}
                min={field.min}
                max={field.max}
                step={field.type === 'currency' ? 0.01 : field.step}
                inputMode={field.type === 'currency' || field.type === 'number' ? 'decimal' : undefined}
                value={String(values[field.name] ?? '')}
                onChange={(event) =>
                  setValues((current) => ({ ...current, [field.name]: event.target.value }))
                }
              />
            )}
            {field.hint ? <p className="app-form__hint">{field.hint}</p> : null}
          </div>
        );
      })}

      {children}

      <div className="app-form__actions">
        <button type="submit" className="btn btn--primary" disabled={submitting}>
          {submitting ? 'Saving…' : submitLabel}
        </button>
      </div>
    </form>
  );
}
