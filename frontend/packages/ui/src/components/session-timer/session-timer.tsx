/**
 * SessionTimer — shared component.
 *
 * Counts down a hotspot session from an ISO expiry. It renders the remaining
 * time as text and updates once a second; when the expiry passes it reports
 * "Expired" instead of negative time.
 */

'use client';

import { useEffect, useState } from 'react';

function format(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const seconds = total % 60;
  return [hours, minutes, seconds]
    .map((part) => String(part).padStart(2, '0'))
    .join(':');
}

export function SessionTimer({
  expiresAt,
  label = 'Session remaining',
}: {
  expiresAt: string;
  label?: string;
}) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  const remaining = new Date(expiresAt).getTime() - now;
  return (
    <span className="nou-session-timer" role="timer" aria-label={label}>
      <span className="app-form__hint">{label}</span>
      <strong className="mono">{remaining > 0 ? format(remaining) : 'Expired'}</strong>
    </span>
  );
}
