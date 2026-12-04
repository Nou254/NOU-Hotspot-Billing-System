import type { Metadata, Viewport } from "next";

import { THEME_INIT_SCRIPT } from "@nou/ui/src/lib/theme-init";
import { PwaRegistration } from "@nou/ui/src/pwa/register";

import { SiteFooter } from "../components/site-footer";
import { SiteHeader } from "../components/site-header";

import "../styles/globals.css";

export const metadata: Metadata = {
  title: {
    default: "NOU Digital Systems — Hotspot Billing Platform",
    template: "%s · NOU Digital Systems",
  },
  description:
    "The hotspot billing platform for Kenyan ISPs: packages, M-Pesa collections, provisioning and subscriber self-service.",
  robots: { index: true, follow: true },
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
        <SiteHeader />
        {children}
        <SiteFooter />
        <PwaRegistration />
      </body>
    </html>
  );
}
