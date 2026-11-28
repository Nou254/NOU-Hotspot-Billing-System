import { chromium } from "@playwright/test";
const t0 = Date.now();
const b = await chromium.launch({ channel: "chromium", args: ["--single-process","--no-zygote","--no-sandbox","--disable-gpu","--disable-dev-shm-usage","--disable-crash-reporter"] });
console.log("launch", Date.now() - t0);
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
console.log("context", Date.now() - t0);
const p = await ctx.newPage();
console.log("page", Date.now() - t0);
const urls = [
  "http://localhost:3005/?tenant=safarinet&theme=light",
  "http://localhost:3005/signup?tenant=safarinet&theme=light",
  "http://localhost:3001/?tenant=safarinet&theme=light",
  "http://localhost:3001/plans?tenant=safarinet&theme=light",
  "http://localhost:3003/dashboard?tenant=safarinet&theme=light",
  "http://localhost:3004/dashboard?tenant=safarinet&theme=light",
];
for (const u of urls) {
  const s = Date.now();
  let status = 0;
  try { const r = await p.goto(u, { waitUntil: "domcontentloaded", timeout: 25000 }); status = r?.status() ?? 0; } catch (e) { status = -1; }
  const nav = Date.now() - s;
  const marker = await p.evaluate(() => document.querySelector("[data-screen]")?.getAttribute("data-screen") ?? "none").catch(() => "err");
  console.log(`${new URL(u).port}${new URL(u).pathname} status=${status} nav=${nav}ms marker=${marker} total=${Date.now()-t0}`);
}
process.exit(0);
