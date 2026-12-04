/**
 * RouterStatus — shared component.
 *
 * Shows the control-plane state of a router with an explicit label and the
 * time of the last heartbeat. The dot is decorative.
 */

import { cn } from '../../lib/cn';

const LABEL: Record<string, string> = {
  online: 'Online',
  offline: 'Offline',
  degraded: 'Degraded',
  pending: 'Pending enrollment',
  provisioning: 'Provisioning',
};

export function RouterStatus({
  status,
  lastSeen,
  className,
}: {
  status: string;
  lastSeen?: string | null;
  className?: string;
}) {
  return (
    <span className={cn('nou-router-status', className)}>
      <span
        className={cn('nou-router-status__dot', `nou-router-status__dot--${status}`)}
        aria-hidden="true"
      />
      <span>{LABEL[status] ?? status.replaceAll('_', ' ')}</span>
      {lastSeen ? (
        <span className="app-form__hint">Last seen {lastSeen}</span>
      ) : null}
    </span>
  );
}
