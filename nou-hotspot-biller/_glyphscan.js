// Scans UI source for emoji and arrow glyphs. Writes findings to _glyphs.out.
const fs = require('fs');
const path = require('path');

const ROOTS = ['apps', 'packages'];
const EXT = new Set(['.tsx', '.ts', '.jsx', '.js', '.css', '.json', '.html']);

const PICTO = /\p{Extended_Pictographic}/u;
const ARROW = /[\u2190-\u21FF\u2794-\u27BF\u27F0-\u27FF\u2900-\u297F\u2B00-\u2BFF\u25B2-\u25C3\u25BA\u25C4\u2039\u203A\u00AB\u00BB]/;
const SKIP_DIRS = new Set(['node_modules', '.next', 'dist', 'build', '.turbo', 'coverage', 'out']);

const findings = [];
let scanned = 0;

function walk(dir) {
  let entries;
  try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch (_) { return; }
  for (const e of entries) {
    if (SKIP_DIRS.has(e.name)) continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) { walk(p); continue; }
    if (!EXT.has(path.extname(e.name))) continue;
    scanned++;
    const text = fs.readFileSync(p, 'utf8');
    const lines = text.split(/\r?\n/);
    lines.forEach((line, i) => {
      for (const ch of line) {
        if (PICTO.test(ch) || ARROW.test(ch)) {
          const cp = 'U+' + ch.codePointAt(0).toString(16).toUpperCase().padStart(4, '0');
          findings.push(`${p}:${i + 1}: ${cp} ${JSON.stringify(ch)}  | ${line.trim().slice(0, 120)}`);
          break;
        }
      }
    });
  }
}

for (const r of ROOTS) walk(r);

const head = [
  'glyph scan',
  `files scanned: ${scanned}`,
  `findings: ${findings.length}`,
  '',
];
fs.writeFileSync('_glyphs.out', head.concat(findings).join('\n'));
console.log(`scanned=${scanned} findings=${findings.length}`);
