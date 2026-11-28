#!/usr/bin/env node
/**
 * Aggregate the capture output into manifest.json + index.html and verify the
 * image count. Exits non-zero when images are missing.
 */
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const OUTPUT = join(HERE, "..", "output");
const META = join(OUTPUT, ".meta");
const THEMES = ["light", "dark"];
const BREAKPOINTS = ["desktop", "mobile"];
const EXPECTED = 540;

function readMeta() {
  if (!existsSync(META)) return [];
  return readdirSync(META)
    .filter((name) => name.endsWith(".json"))
    .map((name) => {
      const meta = JSON.parse(readFileSync(join(META, name), "utf8"));
      const absolute = join(OUTPUT, meta.theme, meta.breakpoint, meta.file);
      if (existsSync(absolute)) {
        const bytes = statSync(absolute).size;
        meta.bytes = bytes;
        meta.sha256 = createHash("sha256").update(readFileSync(absolute)).digest("hex");
      }
      return meta;
    })
    .sort((a, b) => `${a.app}${a.id}${a.breakpoint}${a.theme}`.localeCompare(`${b.app}${b.id}${b.breakpoint}${b.theme}`));
}

function countImages() {
  let count = 0;
  for (const theme of THEMES) {
    for (const breakpoint of BREAKPOINTS) {
      const directory = join(OUTPUT, theme, breakpoint);
      if (!existsSync(directory)) continue;
      count += readdirSync(directory).filter((name) => name.endsWith(".png")).length;
    }
  }
  return count;
}

const meta = readMeta();
const total = countImages();
const missingRoutes = meta.filter((item) => item.status === 0 || item.status >= 400);
const empty = meta.filter((item) => item.bytes < 1024);

writeFileSync(
  join(OUTPUT, "manifest.json"),
  JSON.stringify(
    {
      generatedAt: new Date().toISOString(),
      expectedImages: EXPECTED,
      capturedImages: total,
      screens: meta,
      missingRoutes: missingRoutes.map((item) => ({
        id: item.id,
        app: item.app,
        path: item.path,
        status: item.status,
      })),
      emptyImages: empty.map((item) => item.file),
    },
    null,
    2,
  ),
);

const grouped = new Map();
for (const item of meta) {
  const key = `${item.app}--${item.id}`;
  if (!grouped.has(key)) grouped.set(key, { ...item, variants: [] });
  grouped.get(key).variants.push(item);
}

const cards = [...grouped.values()]
  .map((screen) => {
    const variants = THEMES.flatMap((theme) =>
      BREAKPOINTS.map((breakpoint) => {
        const variant = screen.variants.find(
          (item) => item.theme === theme && item.breakpoint === breakpoint,
        );
        if (!variant) return "";
        const src = `${variant.theme}/${variant.breakpoint}/${variant.file}`;
        return `<figure><img loading="lazy" src="${src}" alt="${screen.name} ${variant.theme} ${variant.breakpoint}"><figcaption>${variant.theme} · ${variant.breakpoint}</figcaption></figure>`;
      }),
    ).join("");
    const badge =
      screen.status === 0 || screen.status >= 400
        ? `<span class="badge">HTTP ${screen.status || "no response"}</span>`
        : `<span class="badge ok">${screen.kind}</span>`;
    return `<section><header><h2>${screen.id} — ${screen.name}</h2>${badge}
      <code>${screen.app} ${screen.path}</code></header><div class="grid">${variants}</div></section>`;
  })
  .join("\n");

const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>N.O.U. Hotspot Biller — screen gallery</title>
<style>
:root{color-scheme:light}
body{font-family:Inter,system-ui,sans-serif;margin:0;padding:32px;background:#F8FAFC;color:#0F172A}
h1{font-size:24px;margin:0 0 4px}p.meta{color:#475569;margin:0 0 24px}
section{background:#fff;border:1px solid #E2E8F0;border-radius:12px;padding:16px;margin-bottom:20px}
header{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
h2{font-size:15px;margin:0}
code{color:#475569;font-size:12px}
.badge{background:#E0F2FE;color:#075985;border-radius:999px;padding:2px 8px;font-size:11px}
.badge.ok{background:#DCFCE7;color:#166534}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
figure{margin:0}img{width:100%;border:1px solid #E2E8F0;border-radius:8px;display:block}
figcaption{font-size:11px;color:#64748B;margin-top:4px}
</style></head><body>
<h1>Screen gallery — ${total} images</h1>
<p class="meta">${meta.length} screens and states · ${EXPECTED} expected · generated ${new Date().toISOString()}</p>
${cards}
</body></html>`;

writeFileSync(join(OUTPUT, "index.html"), html);

console.log(`captured ${total}/${EXPECTED} images across ${meta.length} screens`);
if (missingRoutes.length) {
  console.warn(`${missingRoutes.length} captures returned a non-2xx status`);
}
if (empty.length) {
  console.warn(`${empty.length} captures are suspiciously small`);
}
if (total !== EXPECTED) {
  console.error(`expected ${EXPECTED} images, found ${total}`);
  process.exit(1);
}
