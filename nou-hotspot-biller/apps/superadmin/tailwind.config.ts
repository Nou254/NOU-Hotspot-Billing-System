import type { Config } from 'tailwindcss';
import shared from '../../packages/ui/tailwind.config';

/**
 * superadmin — the same tokens, the application's content paths (R11.2, R11.3).
 * All colour values resolve to CSS variables; no raw palette value here.
 */
const config: Config = {
  ...shared,
  content: [
    './src/**/*.{ts,tsx}',
    '../../packages/ui/src/**/*.{ts,tsx}',
  ],
};

export default config;
