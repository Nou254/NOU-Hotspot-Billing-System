#!/usr/bin/env node
/**
 * Compare this run's image hashes with the baseline manifest.
 * Fails when more than 0.1% of the 540 images changed.
 */
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, "..");
const current = join(ROOT, "output", "manifest.json");
const baseline = join(ROOT, "baseline", "manifest.json");

if (!existsSync(baseline)) {
  console.log("no baseline manifest; treat this run as the baseline");
  process.exit(0);
}
if (!existsSync(current)) {
  console.error("current manifest missing; capture did not run");
  process.exit(1);
}

const now = JSON.parse(readFileSync(current, "utf8"));
const before = JSON.parse(readFileSync(baseline, "utf8"));
const beforeByFile = new Map(
  (before.screens ?? []).map((screen) => [`${screen.theme}/${screen.breakpoint}/${screen.file}`, screen.sha256]),
);

let compared = 0;
const changed = [];
for (const screen of now.screens ?? []) {
  const key = `${screen.theme}/${screen.breakpoint}/${screen.file}`;
  const previous = beforeByFile.get(key);
  if (!previous) continue;
  compared += 1;
  if (previous !== screen.sha256) changed.push(key);
}

const budget = Math.floor(compared * 0.001);
console.log(`compared ${compared} images; ${changed.length} changed; budget ${budget}`);
for (const file of changed.slice(0, 25)) console.log(`  changed: ${file}`);

if (compared === 0) {
  console.error("no comparable images; baseline format mismatch");
  process.exit(1);
}
if (changed.length > budget) {
  console.error("visual regression exceeds 0.1% budget");
  process.exit(1);
}
console.log("within budget");
