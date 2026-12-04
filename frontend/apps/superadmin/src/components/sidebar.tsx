/**
 * sidebar — superadmin navigation.
 * Specification: docs/design-system/components.md
 */

'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Icon } from '@nou/ui/src/components/icon';

const NAV_ITEMS = [
  { label: 'Dashboard', href: '/dashboard', icon: 'check' },
  { label: 'Tenants', href: '/tenants', icon: 'shield' },
  { label: 'Plans', href: '/plans', icon: 'info' },
  { label: 'Invoices', href: '/invoices', icon: 'clock' },
  { label: 'Audit', href: '/audit', icon: 'mail' },
  { label: 'Infrastructure', href: '/infrastructure/routers', icon: 'paused' },
  { label: 'Settings', href: '/settings/global', icon: 'warning' },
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
