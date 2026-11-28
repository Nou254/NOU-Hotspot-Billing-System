/** CheckoutForm — captive-portal component.
 *  Renders the C3 checkout: package summary, the mobile number field, a
 *  payment channel selector, the auto-renew consent checkbox and the Pay
 *  button. On submission it POSTs to the captive payment endpoint and hands
 *  control to C4, or re-renders with the C5 state when the initiation fails.
 *  The caller supplies the package, the available channels and the current
 *  form state so it stays unused in a static preview.
 */ import { useState } from 'react';

export type CheckoutFormProps = {
  packageId: string;
  name: string;
  speed: string;
  cap: string;
  duration: string;
  price: string;
  currency: string;
  channels: Array<{ id: string; name: string; description: string }>;
  selectedChannel: string;
  phone: string;
  autoRenew: boolean;
  onChannelChange: (id: string) => void;
  onPhoneChange: (value: string) => void;
  onRenewChange: (value: boolean) => void;
  onSubmit: (event: React.FormEvent) => void;
  failure?: { message: string; reason?: string };
  submitDisabled?: boolean;
  submittingLabel?: string;
  onBack?: string;
};

export function CheckoutForm({
  packageId,
  name,
  speed,
  cap,
  duration,
  price,
  currency,
  channels,
  selectedChannel,
  phone,
  autoRenew,
  onChannelChange,
  onPhoneChange,
  onRenewChange,
  onSubmit,
  failure,
  submitDisabled = false,
  submittingLabel = 'Paying…',
  onBack = '/portal/plans',
}: CheckoutFormProps) {
  return (
    <div className="c3">
      <header className="c3__header">
        <div>
          <p className="c3__kicker">Checkout</p>
          <h1 className="c3__title">{name}</h1>
        </div>
        <a className="c3__back" href={onBack}>
          <svg viewBox="0 0 24 24" className="c3__back-icon" aria-hidden="true">
            <polyline points="15 18 9 12 15 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>Back</span>
        </a>
      </header>

      <div className="c3__summary">
        <p>
          <span className="c3__summary-label">Package</span>
          <span className="c3__summary-value">{name}</span>
        </p>
        <p>
          <span className="c3__summary-label">Speed</span>
          <span className="c3__summary-value">{speed}</span>
        </p>
        <p>
          <span className="c3__summary-label">Data cap</span>
          <span className="c3__summary-value">{cap}</span>
        </p>
        <p>
          <span className="c3__summary-label">Duration</span>
          <span className="c3__summary-value">{duration}</span>
        </p>
        <p>
          <span className="c3__summary-label">Price</span>
          <span className="c3__summary-value">
            {currency} {price}
          </span>
        </p>
      </div>

      {failure ? (
        <div className="c5">
          <span className="c5__icon" aria-hidden="true">!</span>
          <p className="c5__lead">Payment failed</p>
          <p className="c5__reason">{failure.message}</p>
          <form method="post" className="c5__form">
            <input type="hidden" name="packageId" value={packageId} />
            <input type="hidden" name="channel" value={selectedChannel} />
            <input type="hidden" name="phone" value={phone} />
            <input type="hidden" name="renew" value={autoRenew ? 'on' : 'off'} />
            <button type="submit" className="c5__retry">
              Try again
            </button>
          </form>
        </div>
      ) : (
        <form method="post" className="c3__form" onSubmit={onSubmit} noValidate>
          <div className="c3__field">
            <label htmlFor="phone">Mobile number</label>
            <input
              id="phone"
              name="phone"
              type="tel"
              inputMode="tel"
              autoComplete="tel"
              placeholder="+254 7XX XXX XXX"
              value={phone}
              onChange={(e) => onPhoneChange(e.target.value)}
              required
              pattern="^\+?254\d{9}$"
            />
          </div>

          <div className="c3__field">
            <label htmlFor="channel">Pay with</label>
            <select
              id="channel"
              name="channel"
              value={selectedChannel}
              onChange={(e) => onChannelChange(e.target.value)}
            >
              {channels.map((ch) => (
                <option key={ch.id} value={ch.id}>
                  {ch.name} — {ch.description}
                </option>
              ))}
            </select>
          </div>

          <label className="c3__check">
            <input
              type="checkbox"
              name="renew"
             checked={autoRenew}
              onChange={(e) => onRenewChange(e.target.checked)}
            />
            <span>Auto-renew this subscription</span>
          </label>

          <button type="submit" className="c3__submit" disabled={submitDisabled}>
            {submitDisabled ? submittingLabel : 'Pay now'}
          </button>
        </form>
      )}

      <p className="c3__foot">
        <a href="mailto:support@nouhb.ke">Need help? Contact support</a>
      </p>
    </div>
  );
}
