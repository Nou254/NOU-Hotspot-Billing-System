/**
 * Token gate (R2.1): components must not contain raw hex, rgb() or hsl()
 * values in class names or inline styles. Colours come from semantic tokens.
 */
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { extname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = fileURLToPath(new URL('.', import.meta.url));
const root = join(here, '..', '..', '..');
const targets = [join(root, 'packages', 'ui', 'src'), join(root, 'apps')];

const RAW_COLOUR = /(#[0-9a-fA-F]{3,8}\b|\b(?:rgb|rgba|hsl|hsla)\()/;
const SKIP_DIRS = new Set(['node_modules', '.next', 'out', 'dist', 'tokens']);

function walk(directory: string): string[] {
  const files: string[] = [];
  for (const entry of readdirSync(directory)) {
    if (SKIP_DIRS.has(entry)) continue;
    const path = join(directory, entry);
    if (statSync(path).isDirectory()) {
      files.push(...walk(path));
    } else if (['.ts', '.tsx'].includes(extname(path)) && !path.includes('.stories.')) {
      files.push(path);
    }
  }
  return files;
}

const violations: string[] = [];
for (const target of targets) {
  for (const file of walk(target)) {
    const lines = readFileSync(file, 'utf8').split(/\r?\n/);
    lines.forEach((line, index) => {
      const isStyled = line.includes('className') || line.includes('style=');
      if (isStyled && RAW_COLOUR.test(line)) {
        violations.push(`${relative(root, file)}:${index + 1}: ${line.trim()}`);
      }
    });
  }
}

if (violations.length > 0) {
  console.error('Raw colour values found in styled markup (R2.1):');
  for (const violation of violations) console.error(`  ${violation}`);
  process.exit(1);
}
console.log('token check passed: no raw colours in styled markup');
