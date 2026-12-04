/**
 * ProgressBar — shared component.
 *
 * Exposes a determinate progressbar with a visible percentage. The value is
 * clamped so an over-cap usage still renders a valid ARIA range.
 */

import { cn } from '../../lib/cn';

export function ProgressBar({
  value,
  max = 100,
  label,
  showValue = true,
  tone = 'default',
  className,
}: {
  value: number;
  max?: number;
  label: string;
  showValue?: boolean;
  tone?: 'default' | 'warning' | 'danger';
  className?: string;
}) {
  const safeMax = max > 0 ? max : 100;
  const safeValue = Math.min(Math.max(value, 0), safeMax);
  const percent = Math.round((safeValue / safeMax) * 100);
  return (
    <div className={cn('nou-progress', className)}>
      <div className="nou-progress__head">
        <span>{label}</span>
        {showValue ? <span>{percent}%</span> : null}
      </div>
      <div
        className={cn('nou-progress__track', `nou-progress__track--${tone}`)}
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={safeMax}
        aria-valuenow={safeValue}
      >
        <span className="nou-progress__fill" style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}
