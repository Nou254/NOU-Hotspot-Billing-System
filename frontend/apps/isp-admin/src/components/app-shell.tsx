/**
 * app-shell — isp-admin layout wrapper.
 * Specification: docs/design-system/components.md
 */

import Link from 'next/link';

import { Sidebar } from './sidebar';
import { TopNav } from './top-nav';

interface AppShellProps {
  userName?: string;
  tenant?: string;
  children?: React.ReactNode;
}

export function AppShell({ userName, tenant, children }: AppShellProps) {
  return (
    <div className="app-shell">
      <aside className="app-shell__sidebar">
        <div className="app-shell__brand">
          <svg className="app-shell__logo" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 21s7-3.2 7-9V5.8L12 3 5 5.8V12c0 5.8 7 9 7 9Z" />
            <path d="m9 12 2.2 2.2L15.5 10" />
          </svg>
          <div className="app-shell__brand-text">
            <h1>{tenant ?? 'ISP'}</h1>
            <p>Admin</p>
          </div>
        </div>
        <Sidebar />
        <div className="app-shell__footer">
          <Link href="/auth/logout" className="app-shell__logout">
            <svg className="app-shell__logout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
              <polyline points="16 17 21 12 16 7" />
            </svg>
            <span>Sign out</span>
          </Link>
        </div>
      </aside>
      <div className="app-shell__workspace">
        <TopNav userName={userName} tenant={tenant} />
        <main className="app-shell__content">{children}</main>
      </div>
    </div>
  );
}
