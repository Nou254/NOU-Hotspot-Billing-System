/**
 * EnforcementBanner — shared component.
 *
 * Explains a service restriction and the next permitted action. The tone
 * follows the enforcement stage, while the wording states the restriction
 * explicitly so colour is never the only signal.
 */

import { cn } from '../../lib/cn';
import { Icon } from '../icon';

export type EnforcementStage =
  | 'warning'
  | 'restricted'
  | 'suspended'
  | 'provisioning';

const COPY: Record<EnforcementStage, { title: string; detail: string }> = {
  warning: {
    title: 'Payment overdue',
    detail: 'Service continues while the grace period runs.',
  },
  restricted: {
    title: 'Service restricted',
    detail: 'Only the renewal and support pages are available.',
  },
  suspended: {
    title: 'Service suspended',
    detail: 'The connection is paused until the balance is cleared.',
  },
  provisioning: {
    title: 'Service provisioning',
    detail: 'The router is being configured; this usually takes a minute.',
  },
};

export function EnforcementBanner({
  stage,
  detail,
  action,
  className,
}: {
  stage: EnforcementStage;
  detail?: string;
  action?: React.ReactNode;
  className?: string;
}) {
  const copy = COPY[stage];
  return (
    <section
      className={cn(
        'enforcement-banner',
        `enforcement-banner--${stage}`,
        className,
      )}
      role="status"
    >
      <Icon name={stage === 'warning' ? 'warning' : 'paused'} size={20} />
      <div className="enforcement-banner__detail">
        <p className="enforcement-banner__title">{copy.title}</p>
        <p>{detail ?? copy.detail}</p>
      </div>
      {action ? (
        <div className="enforcement-banner__actions">{action}</div>
      ) : null}
    </section>
  );
}
