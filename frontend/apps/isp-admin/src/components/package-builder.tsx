/**
 * package-builder — application-specific component.
 *
 * The package creation form. Values are submitted by the page to the package
 * API; this component only owns the field layout.
 */

"use client";

import { useState } from "react";

export function PackageBuilder({
  onSubmit,
  busy,
  error,
}: {
  onSubmit: (values: { name: string; priceMinor: number; speedKbps: number; months: number }) => void;
  busy?: boolean;
  error?: string;
}) {
  const [name, setName] = useState("");
  const [price, setPrice] = useState("0");
  const [speed, setSpeed] = useState("10000");
  const [months, setMonths] = useState("1");

  return (
    <form
      className="card app-form"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit({
          name,
          priceMinor: Math.round(Number(price) * 100),
          speedKbps: Number(speed),
          months: Number(months),
        });
      }}
    >
      <h2 className="card__title">Package details</h2>
      <div className="app-form__group">
        <label className="app-form__label" htmlFor="package-name">Name</label>
        <input id="package-name" className="app-form__field" value={name} onChange={(event) => setName(event.target.value)} required />
      </div>
      <div className="app-form__group">
        <label className="app-form__label" htmlFor="package-price">Price (KES)</label>
        <input id="package-price" className="app-form__field" type="number" min="0" step="0.01" value={price} onChange={(event) => setPrice(event.target.value)} required />
      </div>
      <div className="app-form__group">
        <label className="app-form__label" htmlFor="package-speed">Speed (kbps)</label>
        <input id="package-speed" className="app-form__field" type="number" min="1" value={speed} onChange={(event) => setSpeed(event.target.value)} required />
      </div>
      <div className="app-form__group">
        <label className="app-form__label" htmlFor="package-months">Billing period (months)</label>
        <input id="package-months" className="app-form__field" type="number" min="1" max="12" value={months} onChange={(event) => setMonths(event.target.value)} required />
      </div>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      <div className="app-form__actions">
        <button className="btn btn--primary" type="submit" disabled={busy}>
          {busy ? "Saving…" : "Create package"}
        </button>
      </div>
    </form>
  );
}
