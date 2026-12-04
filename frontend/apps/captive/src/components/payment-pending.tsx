/** PaymentPending — captive-portal component.
 *  Renders the C4 waiting state: "Check your phone for the M-Pesa prompt",
 *  a masked phone number and a continuation control. Takes the current
 *  payment status and a call to request a resend so the parent page owns the
 *  polling and the 3-minute timeout.
 */
import { Icon } from '@nou/ui/src/components/icon';

export type PaymentPendingProps = {
  status: 'pending' | 'verification_pending' | 'verified' | 'failed';
  maskedPhone: string;
  provider: string;
  onWait: () => void;
  onCancel: () => void;
  onResend?: () => void;
  onVerified?: () => void;
};

export function PaymentPending({
  status,
  maskedPhone,
  provider,
  onWait,
  onCancel,
  onResend,
  onVerified,
}: PaymentPendingProps) {
  if (status === 'verified') {
    return (
      <div className="c6">
        <div className="c6__badge" aria-live="polite">
          <span className="c6__badge-dot" />
          <span className="c6__badge-text">Connected</span>
        </div>
        <h1 className="c6__title">You’re online</h1>
        <p className="c6__sub">Your payment went through. Go ahead and use the internet.</p>
        <button className="c6__action c6__action--primary" id="start-browsing">
          Start browsing
        </button>
      </div>
    );
  }

  return (
    <div className="c4">
      <span className="c4__icon" aria-hidden="true">
        <Icon name="clock" />
      </span>
      <p className="c4__lead">Checking your payment</p>
      <p className="c4__detail">
        Please check your phone for the {provider} prompt.
      </p>
      <p className="c4__masked">{maskedPhone}</p>

      {status === 'pending' && onResend && (
        <div className="c4__row">
          <button className="c4__wait" onClick={onResend}>
            Didn’t receive it? Try again
          </button>
        </div>
      )}

      <div className="c4__options">
        <button className="c4__continue" onClick={onWait}>
          Continue waiting
        </button>
        <button className="c4__cancel" onClick={onCancel}>
          Cancel and retry
        </button>
      </div>

      <p className="c4__foot">
        <a href="mailto:support@nouhb.ke">Contact support</a>
      </p>
    </div>
  );
}
