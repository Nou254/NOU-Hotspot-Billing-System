import { chromium } from "@playwright/test";
const t = Date.now();
const log = (m) => console.log(`${m} ${(Date.now() - t)}ms`);
const b = await chromium.launch({
  channel: "chromium",
  args: ["--single-process", "--no-zygote", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--disable-crash-reporter"],
});
log("launched");
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
await p.setContent("<h1 data-screen style='font:48px sans-serif'>hi</h1>");
log("content");
await p.screenshot({ path: "_launchtest3.png" });
log("shot");
process.exit(0);
