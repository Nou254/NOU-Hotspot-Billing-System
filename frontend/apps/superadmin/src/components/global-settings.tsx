/**
 * global-settings — application-specific component.
 *
 * Edits one platform setting. The API accepts a JSON value under a named key.
 */

"use client";

import { useState } from "react";

export function GlobalSettings({
  settingKey,
  initialValue,
  onSubmit,
}: {
  settingKey: string;
  initialValue: unknown;
  onSubmit: (key: string, value: unknown) => Promise<void> | void;
}) {
  const [value, setValue] = useState(JSON.stringify(initialValue, null, 2));
  const [error, setError] = useState<string | null>(null);

  return (
    <form
      className="card app-form"
      onSubmit={async (event) => {
        event.preventDefault();
        try {
          const parsed = JSON.parse(value) as unknown;
          setError(null);
          await onSubmit(settingKey, parsed);
        } catch {
          setError("The value must be valid JSON.");
        }
      }}
    >
      <h2 className="card__title">{settingKey.replaceAll("_", " ")}</h2>
      <textarea
        className="app-form__field mono"
        rows={8}
        aria-label={`${settingKey} value`}
        value={value}
        onChange={(event) => setValue(event.target.value)}
      />
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      <div className="app-form__actions">
        <button className="btn btn--primary" type="submit">Save setting</button>
      </div>
    </form>
  );
}
