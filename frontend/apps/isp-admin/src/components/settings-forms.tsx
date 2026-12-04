/**
 * settings-forms — application-specific component.
 *
 * Edits one tenant setting key. The API stores settings as JSON values, so the
 * form keeps the key visible and accepts a JSON object.
 */

"use client";

import { useState } from "react";

export function SettingsForms({
  settingKey,
  initialValue,
  onSubmit,
}: {
  settingKey: string;
  initialValue: Record<string, unknown>;
  onSubmit: (key: string, value: Record<string, unknown>) => Promise<void> | void;
}) {
  const [value, setValue] = useState(JSON.stringify(initialValue, null, 2));
  const [error, setError] = useState<string | null>(null);

  return (
    <form
      className="card app-form"
      onSubmit={async (event) => {
        event.preventDefault();
        try {
          const parsed = JSON.parse(value) as Record<string, unknown>;
          setError(null);
          await onSubmit(settingKey, parsed);
        } catch {
          setError("The value must be a JSON object.");
        }
      }}
    >
      <h2 className="card__title">{settingKey.replaceAll("_", " ")}</h2>
      <div className="app-form__group">
        <label className="app-form__label" htmlFor={`setting-${settingKey}`}>Value (JSON)</label>
        <textarea
          id={`setting-${settingKey}`}
          className="app-form__field mono"
          rows={8}
          value={value}
          onChange={(event) => setValue(event.target.value)}
        />
      </div>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      <div className="app-form__actions">
        <button className="btn btn--primary" type="submit">Save setting</button>
      </div>
    </form>
  );
}
