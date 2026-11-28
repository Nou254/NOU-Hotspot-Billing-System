import type { Metadata, Viewport } from "next";

import { PwaRegistration } from "@nou/ui/src/pwa/register";

import "../styles/globals.css";

export const metadata: Metadata = {
  title: {
    default: "Connect to the internet",
    template: "%s · N.O.U. Hotspot",
  },
  description: "Buy a package or redeem a voucher to get online.",
  robots: { index: false, follow: false },
  formatDetection: { telephone: false },
  manifest: "/manifest.webmanifest",
  icons: {
    icon: [
      { url: "/icon.svg", type: "image/svg+xml" },
      { url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
    ],
    apple: "/icons/icon-192.png",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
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
    <html lang="en-KE">
      <body>
        <PwaRegistration />
        {children}
      </body>
    </html>
  );
}
