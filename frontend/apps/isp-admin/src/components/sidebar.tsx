/**
 * sidebar — isp-admin navigation.
 * Specification: docs/design-system/components.md
 */

'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Icon } from '@nou/ui/src/components/icon';

const NAV_ITEMS = [
  { label: 'Dashboard', href: '/dashboard', icon: 'check' },
  { label: 'Subscribers', href: '/subscribers', icon: 'mail' },
  { label: 'Packages', href: '/packages', icon: 'info' },
  { label: 'Vouchers', href: '/vouchers', icon: 'shield' },
  { label: 'Routers', href: '/routers', icon: 'paused' },
  { label: 'Payments', href: '/transactions', icon: 'clock' },
  { label: 'Reports', href: '/reports/usage', icon: 'warning' },
  { label: 'Settings', href: '/settings/branding', icon: 'info' },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <nav className="app-shell__nav" aria-label="Main navigation">
      {NAV_ITEMS.map((item) => (
        <Link
          key={item.href}
          href={item.href}
          className={`app-shell__nav-link${pathname.startsWith(item.href) ? ' app-shell__nav-link--active' : ''}`}
        >
          <Icon name={item.icon as any} className="app-shell__nav-icon" />
          <span>{item.label}</span>
        </Link>
      ))}
    </nav>
  );
}
