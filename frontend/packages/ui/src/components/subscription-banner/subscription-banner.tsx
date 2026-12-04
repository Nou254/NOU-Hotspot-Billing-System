/**
 * SubscriptionBanner — shared component.
 *
 * The customer-facing summary of a non-active subscription. Grace and
 * suspension states name the consequence and the next action, with a visible
 * renewal link rather than colour-only urgency.
 */

import { cn } from '../../lib/cn';
import { Icon } from '../icon';

export type SubscriptionState =
  | 'grace'
  | 'suspended'
  | 'ended'
  | 'pending_activation';

const COPY: Record<SubscriptionState, { title: string; detail: string }> = {
  grace: {
    title: 'Your subscription has expired',
    detail: 'Your service will pause when the grace period ends.',
  },
  suspended: {
    title: 'Your service is paused',
    detail: 'Renew your subscription to restore your connection.',
  },
  ended: {
    title: 'Your subscription has ended',
    detail: 'Choose a package to reconnect.',
  },
  pending_activation: {
    title: 'Activation pending',
    detail: 'Your payment is being confirmed; this page updates automatically.',
  },
};

export function SubscriptionBanner({
  state,
  detail,
  renewHref = '/renew',
  className,
}: {
  state: SubscriptionState;
  detail?: string;
  renewHref?: string;
  className?: string;
}) {
  const copy = COPY[state];
  return (
    <section
      className={cn(
        'cp__state-banner',
        `cp__state-banner--${state === 'grace' ? 'grace' : 'suspended'}`,
        className,
      )}
      role="status"
    >
      <Icon name={state === 'grace' ? 'warning' : 'paused'} size={20} />
      <div>
        <strong>{copy.title}</strong>
        <p>{detail ?? copy.detail}</p>
        <p>
          <a href={renewHref}>Renew now</a>
        </p>
      </div>
    </section>
  );
}
