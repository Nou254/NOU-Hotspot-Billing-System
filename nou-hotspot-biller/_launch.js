const { chromium } = require('@playwright/test');

(async () => {
  console.log('launching system chrome...');
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  console.log('launched', browser.version());
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await page.goto('http://localhost:3005/?tenant=safarinet&theme=light', {
    waitUntil: 'load',
    timeout: 20000,
  });
  console.log('title:', await page.title());
  await page.screenshot({ path: '_t.png' });
  await browser.close();
  console.log('ok');
})().catch((e) => {
  console.error('ERR', e.message);
  process.exit(1);
});
