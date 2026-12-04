/**
 * top-nav — superadmin top bar.
 * Specification: docs/design-system/components.md
 */

import { getSession, logout } from '@nou/ui/src/lib/api';
import Link from 'next/link';

interface TopNavProps {
  userName?: string;
  role?: string;
}

export function TopNav({ userName, role }: TopNavProps) {
  const session = getSession();

  return (
    <header className="app-shell__topbar">
      <div className="app-shell__topbar-left">
        <Link href="/dashboard" className="app-shell__topbar-logo">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 21s7-3.2 7-9V5.8L12 3 5 5.8V12c0 5.8 7 9 7 9Z" />
            <path d="m9 12 2.2 2.2L15.5 10" />
          </svg>
        </Link>
        <span className="app-shell__topbar-name">N.O.U. Platform</span>
      </div>

      <div className="app-shell__topbar-right">
        {session?.tenant ? (
          <span className="app-shell__env-badge">{session.tenant}</span>
        ) : null}
        <div className="app-shell__avatar" title={session?.role}>
          {userName?.charAt(0).toUpperCase() ?? 'U'}
        </div>
        <div className="app-shell__topbar-user-name">{userName}</div>
        <Link href="/auth/logout" className="app-shell__logout">
          <svg className="app-shell__logout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
            <polyline points="16 17 21 12 16 7" />
            <line x1="21" y1="12" x2="9" y2="12" />
          </svg>
          <span>Sign out</span>
        </Link>
      </div>
    </header>
  );
}
