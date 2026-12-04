/**
 * Screen-register gate: the D02 register defines 91 screens. A page added or
 * removed without updating the register must fail CI (frontend.txt D02).
 *
 * P4 (/login) and P5 (/mfa) are one register entry each but two route files:
 * the staff login is served from both the ISP admin and superadmin subdomains.
 * They are the only permitted duplicate screen markers.
 */
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = fileURLToPath(new URL('.', import.meta.url));
const root = join(here, '..', '..', '..');
const appsRoot = join(root, 'apps');
const EXPECTED_SCREENS = 91;
const SHARED_AUTH_SCREENS = new Set(['P4', 'P5']);

function pages(directory: string): string[] {
  const found: string[] = [];
  for (const entry of readdirSync(directory)) {
    if (entry === 'node_modules' || entry === '.next' || entry === 'out') continue;
    const path = join(directory, entry);
    if (statSync(path).isDirectory()) {
      found.push(...pages(path));
    } else if (entry === 'page.tsx') {
      found.push(path);
    }
  }
  return found;
}

const allPages = pages(appsRoot);
const screenIds: string[] = [];
for (const page of allPages) {
  const source = readFileSync(page, 'utf8');
  const match = source.match(/data-screen="([^"]+)"/);
  if (!match?.[1]) {
    console.error(`${relative(root, page)} has no data-screen marker`);
    process.exit(1);
  }
  screenIds.push(match[1]);
}

const duplicates = [...new Set(screenIds.filter((id, index) => screenIds.indexOf(id) !== index))];
const unexpected = duplicates.filter((id) => !SHARED_AUTH_SCREENS.has(id));
if (unexpected.length > 0) {
  console.error(`duplicate screen ids outside the shared auth allowlist: ${unexpected.join(', ')}`);
  process.exit(1);
}

const distinct = new Set(screenIds);
if (distinct.size !== EXPECTED_SCREENS) {
  const missing = EXPECTED_SCREENS - distinct.size;
  console.error(
    `screen register mismatch: found ${distinct.size} distinct screens across ${allPages.length} routes, expected ${EXPECTED_SCREENS} (${missing} missing)`,
  );
  process.exit(1);
}

console.log(
  `screen register passed: ${distinct.size} screens across ${allPages.length} routes (P4/P5 shared)`,
);
