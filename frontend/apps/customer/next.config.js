/**
 * Server-rendered application.
 * Specification: Chapter 1 §1.4, Chapter 22.
 */
const nextConfig = {
  reactStrictMode: true,
  output: 'standalone',
  transpilePackages: ['@nou/ui'],
  experimental: { typedRoutes: false },
};

module.exports = nextConfig;
