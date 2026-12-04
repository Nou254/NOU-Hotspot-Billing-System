/**
 * Contrast gate (R4.5): every semantic text/background pair used by the design
 * system must meet WCAG AA (4.5:1) in both themes. Values are read from the
 * token source, so changing a token cannot silently fail the gate.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { contrastRatio } from '../src/lib/contrast';

const here = fileURLToPath(new URL('.', import.meta.url));
const css = readFileSync(
  join(here, '..', 'src', 'tokens', 'colors.css'),
  'utf8',
);
const mediaStart = css.indexOf('@media (prefers-color-scheme: dark)');
const explicitDark = css.indexOf('[data-theme="dark"]');
const lightSection = css.slice(0, mediaStart);
const darkSection = css.slice(explicitDark);

function variables(section: string): Map<string, string> {
  const values = new Map<string, string>();
  for (const match of section.matchAll(/(--color-[a-z-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) {
    if (match[1] && match[2]) values.set(match[1], match[2]);
  }
  return values;
}

const PAIRS: Array<[string, string]> = [
  ['--color-text-primary', '--color-surface-page'],
  ['--color-text-secondary', '--color-surface-page'],
  ['--color-text-muted', '--color-surface-page'],
  ['--color-text-primary', '--color-surface-default'],
  ['--color-action-primary-fg', '--color-action-primary'],
  ['--color-action-destructive-fg', '--color-action-destructive'],
  ['--color-status-success', '--color-surface-default'],
  ['--color-status-warning', '--color-surface-default'],
  ['--color-status-danger', '--color-surface-default'],
  ['--color-status-info', '--color-surface-default'],
];

let failed = false;
for (const [theme, section] of [
  ['light', lightSection],
  ['dark', darkSection],
] as const) {
  const values = variables(section);
  for (const [foreground, background] of PAIRS) {
    const fg = values.get(foreground);
    const bg = values.get(background);
    if (!fg || !bg) {
      console.error(`${theme}: missing token ${!fg ? foreground : background}`);
      failed = true;
      continue;
    }
    const ratio = contrastRatio(fg, bg);
    const status = ratio >= 4.5 ? 'pass' : 'FAIL';
    console.log(`${status} ${theme} ${foreground} on ${background}: ${ratio.toFixed(2)}:1`);
    if (ratio < 4.5) failed = true;
  }
}

if (failed) {
  console.error('contrast gate failed');
  process.exit(1);
}
console.log('contrast gate passed');
