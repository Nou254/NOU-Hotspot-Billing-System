import type { Metadata, Viewport } from "next";

import { THEME_INIT_SCRIPT } from "@nou/ui/src/lib/theme-init";
import { PwaRegistration } from "@nou/ui/src/pwa/register";

import "../styles/globals.css";

export const metadata: Metadata = {
  title: {
    default: "ISP Admin",
    template: "%s · N.O.U. Hotspot",
  },
  description: "Operate subscribers, packages, routers and billing.",
  robots: { index: false, follow: false },
  manifest: "/manifest.webmanifest",
  icons: {
    icon: [
      { url: "/icon.svg", type: "image/svg+xml" },
      { url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
    ],
    apple: "/icons/icon-192.png",
  },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#087EAD" },
    { media: "(prefers-color-scheme: dark)", color: "#101010" },
  ],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en-KE" data-theme="light" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body>
        <a className="skip-link" href="#main-content">
          Skip to content
        </a>
        <div className="app-shell">
          <aside className="app-shell__sidebar">
            <div className="app-shell__brand">
              <svg
                className="app-shell__logo"
                viewBox="0 0 32 32"
                aria-hidden="true"
              >
                <circle
                  cx="16"
                  cy="16"
                  r="14"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.5"
                />
                <path
                  d="M16 6v10l4.5 3"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <span className="app-shell__brand-text">N.O.U.</span>
            </div>
            <nav className="app-shell__nav" aria-label="ISP admin">
              <a
                className="app-shell__nav-link app-shell__nav-link--active"
                href="/dashboard"
              >
                <svg
                  viewBox="0 0 24 24"
                  className="app-shell__nav-icon"
                  aria-hidden="true"
                >
                  <rect x="3" y="3" width="7" height="9" rx="1" />
                  <rect x="14" y="3" width="7" height="5" rx="1" />
                  <rect x="14" y="12" width="7" height="9" rx="1" />
                  <rect x="3" y="16" width="7" height="5" rx="1" />
                </svg>
                <span>Dashboard</span>
              </a>
              <a className="app-shell__nav-link" href="/routers">
                <svg
                  viewBox="0 0 24 24"
                  className="app-shell__nav-icon"
                  aria-hidden="true"
                >
                  <circle cx="12" cy="12" r="3" />
                  <circle
                    cx="12"
                    cy="12"
                    r="6"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeDasharray="4 3"
                  />
                </svg>
                <span>Routers</span>
              </a>
              <a className="app-shell__nav-link" href="/subscribers">
                <svg
                  viewBox="0 0 24 24"
                  className="app-shell__nav-icon"
                  aria-hidden="true"
                >
                  <circle cx="12" cy="8" r="4" />
                  <path
                    d="M4 21c0-4 3.6-7 8-7s8 3 8 7"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
                <span>Subscribers</span>
              </a>
              <a className="app-shell__nav-link" href="/packages">
                <svg
                  viewBox="0 0 24 24"
                  className="app-shell__nav-icon"
                  aria-hidden="true"
                >
                  <path
                    d="M20 7h-4V4a1 1 0 0 0-1-1H4a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-3"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                  <path
                    d="M4 7v10h16V7"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
                <span>Packages</span>
              </a>
              <a className="app-shell__nav-link" href="/transactions">
                <svg
                  viewBox="0 0 24 24"
                  className="app-shell__nav-icon"
                  aria-hidden="true"
                >
                  <circle cx="12" cy="12" r="9" />
                  <path
                    d="M12 8v8M8 12h8"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
                <span>Transactions</span>
              </a>
              <a className="app-shell__nav-link" href="/settings/general">
                <svg
                  viewBox="0 0 24 24"
                  className="app-shell__nav-icon"
                  aria-hidden="true"
                >
                  <circle cx="12" cy="12" r="3" />
                  <path
                    d="M12 1v2M12 21v2M4.2 4.2l1.4 1.4M20.4 20.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M20.4 3.6l1.4-1.4"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
                <span>Settings</span>
              </a>
            </nav>
            <div className="app-shell__footer">
              <a className="app-shell__logout" href="/logout">
                <svg
                  viewBox="0 0 24 24"
                  className="app-shell__logout-icon"
                  aria-hidden="true"
                >
                  <path
                    d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                  <path
                    d="M16 17l5-5-5-5"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                  <path
                    d="M20 12H9"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
                <span>Log out</span>
              </a>
            </div>
          </aside>

          <main className="app-shell__workspace" id="main-content">
            <header className="app-shell__topbar">
              <div className="app-shell__topbar-left">
                <svg
                  className="app-shell__topbar-logo"
                  viewBox="0 0 32 32"
                  aria-hidden="true"
                >
                  <circle
                    cx="16"
                    cy="16"
                    r="14"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.5"
                  />
                  <path
                    d="M16 6v10l4.5 3"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
                <span className="app-shell__topbar-name">ISP Admin</span>
              </div>
              <div className="app-shell__topbar-right">
                <span className="app-shell__topbar-user">
                  <span className="app-shell__avatar" aria-hidden="true">
                    JO
                  </span>
                  <span className="app-shell__topbar-user-name">
                    Jamila Otieno
                  </span>
                </span>
              </div>
            </header>

            {children}
          </main>
        </div>
        <PwaRegistration />
      </body>
    </html>
  );
}
