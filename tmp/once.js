const fs = require('fs');
const path = require('path');
const { chromium } = require('@playwright/test');

const CACHE = path.join(require('os').homedir(), 'AppData', 'Local', 'ms-playwright',
  'chromium_headless_shell-1248', 'chrome-headless-shell-win64',
  'chrome-headless-shell.exe');

const OUT = path.join(__dirname, '_once.out');

(async () => {
  const b = await chromium.launch({ executablePath: CACHE });
  const p = await b.newPage();
  p.setViewportSize({ width: 1440, height: 900 });
  const target = 'http://localhost:3004/?tenant=safarinet&theme=light';
  let status = 0, htmlLen = 0, ok = false, png = 0, err = null;
  try {
    const res = await p.goto(target, { waitUntil: 'domcontentloaded', timeout: 25000 });
    status = res ? res.status() : 0;
    await p.waitForTimeout(1500);
    htmlLen = (await p.content()).length;
    ok = await p.evaluate(() => document.querySelector('[data-screen]') !== null);
    await p.screenshot({ path: path.join(__dirname, '_once-superadmin-light.png') });
    png = fs.existsSync(path.join(__dirname, '_once-superadmin-light.png'))
      ? fs.statSync(path.join(__dirname, '_once-superadmin-light.png')).size : 0;
  } catch (e) {
    err = e.message.split('\n')[0];
  }
  await b.close();
  fs.writeFileSync(OUT, JSON.stringify({ target, status, htmlLen, ok, png, err }, null, 2));
  console.log('target', target);
  console.log('status', status);
  console.log('htmlLen', htmlLen);
  console.log('hasDataScreen', ok);
  console.log('png', png);
  console.log('err', err);
})().catch(e => {
  fs.writeFileSync(OUT, JSON.stringify({ err: e.message.split('\n')[0] }, null, 2));
  console.log('FATAL', e.message.split('\n')[0]);
});
