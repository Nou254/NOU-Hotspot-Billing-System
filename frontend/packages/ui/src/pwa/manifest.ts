/**
 * One PWA manifest shape for every app. Each app supplies its own name and
 * start URL; icons and colours stay consistent so the installed app looks the
 * same wherever it is launched from.
 */

export type PwaShortcut = {
  name: string;
  url: string;
  description?: string;
};

export type PwaManifestInput = {
  name: string;
  shortName: string;
  description: string;
  startUrl?: string;
  themeColor?: string;
  backgroundColor?: string;
  shortcuts?: PwaShortcut[];
};

export type PwaManifest = {
  name: string;
  short_name: string;
  description: string;
  id: string;
  start_url: string;
  scope: string;
  display: 'standalone';
  orientation: 'portrait-primary';
  background_color: string;
  theme_color: string;
  lang: string;
  dir: 'ltr';
  categories: string[];
  icons: Array<{ src: string; sizes: string; type: string; purpose?: string }>;
  shortcuts?: PwaShortcut[];
};

export const PWA_THEME_COLOR = '#087EAD';
export const PWA_BACKGROUND_COLOR = '#FFFFFF';

export const PWA_ICONS = [
  { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
  { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
  { src: '/icons/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
];

export function buildManifest(input: PwaManifestInput): PwaManifest {
  return {
    name: input.name,
    short_name: input.shortName,
    description: input.description,
    id: '/',
    start_url: input.startUrl ?? '/',
    scope: '/',
    display: 'standalone',
    orientation: 'portrait-primary',
    background_color: input.backgroundColor ?? PWA_BACKGROUND_COLOR,
    theme_color: input.themeColor ?? PWA_THEME_COLOR,
    lang: 'en-KE',
    dir: 'ltr',
    categories: ['business', 'utilities'],
    icons: PWA_ICONS,
    ...(input.shortcuts ? { shortcuts: input.shortcuts } : {}),
  };
}
