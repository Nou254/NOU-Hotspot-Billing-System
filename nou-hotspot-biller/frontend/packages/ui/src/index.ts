/**
 * @nou/ui public surface.
 *
 * Component primitives are individually importable; this barrel exposes the
 * primitives that are safe in both server and client components. Client-only
 * hooks (`useTheme`, `useToast`) are imported by path so a server component
 * cannot accidentally pull them in.
 */

export { cn } from './lib/cn';
export type { ClassValue } from './lib/cn';
export {
  contrastRatio,
  meetsWcagAa,
  parseHex,
  relativeLuminance,
} from './lib/contrast';
export type { Rgb } from './lib/contrast';
export { hexToRgba, withOpacity } from './lib/alpha';
export { THEME_INIT_SCRIPT, THEME_STORAGE_KEY } from './lib/theme-init';
export { Icon } from './components/icon';
export type { IconName, IconProps } from './components/icon';
