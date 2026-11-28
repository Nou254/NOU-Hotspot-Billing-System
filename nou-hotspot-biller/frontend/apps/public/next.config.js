/**
 * Public site and staff authentication (D02 §1.1).
 *
 * Server-rendered: P3 and the staff auth routes validate a token on every
 * request, so they cannot be statically pre-rendered. Specification: Chapter 1
 * §1.4, Chapter 22.
 */
const nextConfig = {
  reactStrictMode: true,
  output: 'standalone',
  transpilePackages: ['@nou/ui'],
};

module.exports = nextConfig;
