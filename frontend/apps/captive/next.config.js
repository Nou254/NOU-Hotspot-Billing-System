/**
 * Captive portal.
 *
 * The register routes carry runtime identifiers (/portal/checkout/:packageId,
 * /portal/pay/:txnId, /portal/connected/:subscriptionId). A static export can
 * only emit dynamic routes known at build time, so `output: 'export'` is not
 * used here: it would either fail the build or 404 every real checkout. If the
 * walled-garden offline requirement (Chapter 17, R9.2–R9.4) is enforced, the
 * Phase 1 delivery must add a build-time route manifest or an SPA fallback
 * rather than pre-rendering a placeholder identifier.
 *
 * This app remains the smallest of the five: no analytics, no web font, no
 * theme JavaScript. Specification: Chapter 17, R9.2–R9.4, R11.4.
 */
const nextConfig = {
  reactStrictMode: true,
  output: 'standalone',
  images: { unoptimized: true },
  transpilePackages: ['@nou/ui'],
};

module.exports = nextConfig;
