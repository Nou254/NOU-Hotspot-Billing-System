/**
 * Avatar — shared component.
 *
 * Shows a subscriber or staff portrait. When no image is supplied the initials
 * carry the identity, so the component never depends on colour alone.
 */

import { cn } from '../../lib/cn';

export interface AvatarProps {
  name: string;
  src?: string | null;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

function initials(name: string): string {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');
}

export function Avatar({ name, src, size = 'md', className }: AvatarProps) {
  const classes = cn('nou-avatar', `nou-avatar--${size}`, className);
  if (src) {
    return <img className={classes} src={src} alt="" width={40} height={40} />;
  }
  return (
    <span className={classes} role="img" aria-label={name}>
      {initials(name)}
    </span>
  );
}
