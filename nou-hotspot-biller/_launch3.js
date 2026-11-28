const fs = require('fs');
const path = require('path');
const { chromium } = require('@playwright/test');

const LOG = path.join(__dirname, '_launch3.log');
const log = (m) => fs.appendFileSync(LOG, `${new Date().toISOString().slice(11, 19)} ${m}\n`);

const exe = path.join(require('os').homedir(), 'AppData', 'Local', 'ms-playwright',
  'chromium_headless_shell-1248', 'chrome-headless-shell-win64', 'chrome-headless-shell.exe');

(async () => {
  log(`exe exists=${fs.existsSync(exe)}`);
  const browser = await chromium.launch({ executablePath: exe });
  log('launch-resolved');
  const page = await browser.newPage();
  log('newPage-resolved');
  await page.setViewportSize({ width: 1440, height: 900 });
  try {
    const res = await page.goto('http://localhost:3005/privacy?tenant=safarinet&theme=light', {
      waitUntil: 'domcontentloaded', timeout: 20000,
    });
    log(`navigated status=${res ? res.status() : 'none'}`);
  } catch (e) {
    log(`nav-err ${e.message.split('\n')[0]}`);
  }
  await page.screenshot({ path: '_probe-ok.png' });
  log('screenshot-written png-bytes='+fs.statSync('_probe-ok.png').size);
  await browser.close();
  log('closed');
  fs.appendFileSync(LOG, 'DONE\n');
  process.exit(0);
})().catch((e) => {
  log('ERROR ' + e.message.split('\n')[0]);
  process.exit(1);
});
