const fs = require('fs');
const path = require('path');
const { chromium } = require('@playwright/test');
const net = require('net');

const LOG = path.join(__dirname, '_fullcapture.log');
const log = (...args) => fs.appendFileSync(LOG, args.join(' ') + '\n');

const CACHE = path.join(require('os').homedir(), 'AppData', 'Local', 'ms-playwright',
  'chromium_headless_shell-1248', 'chrome-headless-shell-win64',
  'chrome-headless-shell.exe');

const OUTPUT = path.join(__dirname, 'screenshots', 'output');
const META = path.join(OUTPUT, '.meta');

const THEMES = ['light', 'dark'];
const BREAKPOINTS = ['desktop', 'mobile'];
const BREAKPOINT_DIM = { desktop: { width: 1440, height: 900 }, mobile: { width: 390, height: 844 } };
const PORTS = { public: 3005, captive: 3001, customer: 3002, 'isp-admin': 3003, superadmin: 3004 };

const manifest = require(path.join(__dirname, 'screenshots', 'fixtures', 'screens.ts'));
const SCREENS = manifest.ALL_SCREENS || [];

function allUp() {
  return Promise.all([3001,3002,3003,3004,3005].map(port => new Promise(resolve => {
    const c = net.connect({ host: '127.0.0.1', port });
    c.on('connect', () => { c.end(); resolve(true); });
    c.on('error', () => resolve(false));
    c.setTimeout(2000, () => { c.destroy(); resolve(false); });
  }))).then(r => r.every(Boolean));
}

function slug(s) {
  return String(s).replace(/[^\w]/g, '').toLowerCase().slice(0, 10);
}

function fileName(screen) {
  const app = slug(screen.app);
  const id = slug(screen.id);
  const ext = screen.breakpoint === 'desktop' ? 'l' : 'm';
  return path.join(OUTPUT, screen.theme, screen.breakpoint,
    `${screen.theme}-${screen.breakpoint}-${app}-${id}-${ext}.png`);
}

function metaPath(screen) {
  return path.join(META, `${screen.theme}-${screen.breakpoint}-${slug(screen.app)}-${slug(screen.id)}.json`);
}

function writeMeta(screen, url, status, file) {
  fs.mkdirSync(META, { recursive: true });
  const meta = {
    id: screen.id, app: screen.app, kind: screen.kind, name: screen.name,
    path: screen.path, theme: screen.theme, breakpoint: screen.breakpoint,
    status, file: path.basename(file), bytes: 0,
  };
  fs.writeFileSync(metaPath(screen), JSON.stringify(meta, null, 2));
}

async function captureScreen(page, screen) {
  const params = new URLSearchParams({ tenant: 'safarinet', theme: screen.theme });
  if (screen.kind === 'state') params.set('state', screen.id);
  const url = `http://localhost:${PORTS[screen.app]}${screen.path}?${params.toString()}`;

  log(`nav ${screen.id} ${screen.theme}/${screen.breakpoint} -> ${url}`);

  let status = 0;
  try {
    const res = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 25000 });
    status = res ? res.status() : 0;
  } catch (e) {
    log(`nav-err ${screen.id}: ${e.message.split('\n')[0]}`);
    status = 0;
  }

  // Apply the theme attribute and localStorage in the page so the CSS matches.
  try {
    await page.evaluate((theme) => {
      document.documentElement.setAttribute('data-theme', theme);
      try { localStorage.setItem('theme', theme); localStorage.setItem('nou-theme', theme); } catch (_) {}
    }, screen.theme);
  } catch (_) {}

  // Wait for the app's own [data-screen] marker (chosen routes render one).
  // Several routes render only after code-split client chunks load, so treat
  // a missing marker as non-fatal and use a longer safety delay instead.
  let markerHit = false;
  try {
    await page.waitForFunction(
      () => document.querySelector('[data-screen]') !== null,
      { timeout: 12000 }
    );
    markerHit = true;
  } catch (_) {
    // Route may not render a marker; proceed anyway after a safety delay.
  }
  await page.waitForTimeout(markerHit ? 150 : 1200);

  const directory = path.join(OUTPUT, screen.theme, screen.breakpoint);
  fs.mkdirSync(directory, { recursive: true });

  const file = fileName(screen);
  await page.screenshot({ path: file, fullPage: false, animations: 'disabled' });
  writeMeta(screen, url, status, file);

  const sz = fs.existsSync(file) ? fs.statSync(file).size : 0;
  log(`done ${screen.id} ${status} ${screen.theme}/${screen.breakpoint} ${path.basename(file)} ${sz}`);
}

async function run() {
  log(`screens drives: ${SCREENS.length}`);

  const matrix = [];
  for (const s of SCREENS) {
    for (const theme of THEMES) {
      for (const b of BREAKPOINTS) matrix.push({ ...s, theme, breakpoint: b });
    }
  }
  log(`matrix ${matrix.length}`);
  if (!fs.existsSync(CACHE)) throw new Error('headless shell not found at ' + CACHE);

  // Partition work across workers.
  const workers = 2;
  const buckets = matrix.reduce((acc, m, idx) => { acc[idx % workers].push(m); return acc; }, [[], []]);

  let doneCount = 0;
  let errCount = 0;

  async function worker(wid, work) {
    log(`worker ${wid} start items=${work.length}`);
    const browser = await chromium.launch({ executablePath: CACHE, args: ['--no-sandbox', '--disable-dev-shm-usage'] });
    const page = await browser.newPage();
    try {
      await page.setViewportSize(BREAKPOINT_DIM.desktop);
      for (const m of work) {
        await page.setViewportSize(BREAKPOINT_DIM[m.breakpoint]);
        await captureScreen(page, m);
        doneCount++;
      }
    } catch (e) {
      log(`worker ${wid} FATAL ${e.stack || e.message}`);
      errCount++;
    } finally {
      await page.close();
      await browser.close();
      log(`worker ${wid} exit`);
    }
  }

  await Promise.all([worker(1, buckets[0]), worker(2, buckets[1])]);

  log(`DONE cnt=${doneCount} matrix=${matrix.length} errs=${errCount}`);

  // Build results.json from .meta (only successfully written entries).
  log('building results.json');
  const metaFiles = fs.existsSync(META) ? fs.readdirSync(META).filter(f => f.endsWith('.json')) : [];
  const results = metaFiles.map(f => JSON.parse(fs.readFileSync(path.join(META, f), 'utf8')));
  const flagged = results.filter(r => !(r.status >= 200 && r.status < 500));
  fs.writeFileSync(path.join(OUTPUT, 'results.json'), JSON.stringify(results, null, 2));
  log(`results.json written: ${results.length} entries, ${flagged.length} flagged`);
  if (flagged.length) {
    log('FLAGGED: ' + JSON.stringify(flagged.map(r => ({ id: r.id, app: r.app, theme: r.theme, breakpoint: r.breakpoint, status: r.status })), null, 2));
  }
  process.exit(flagged.length > 0 ? 1 : 0);
}

if (!fs.existsSync(CACHE)) {
  log('headless shell missing: ' + CACHE);
  process.exit(3);
}

allUp().then(up => {
  if (!up) { log('servers not up'); process.exit(2); }
  run().catch(e => { log('FATAL ' + (e.stack || e.message)); process.exit(1); });
}).catch(e => { log('guard error ' + e.message); process.exit(4); });
