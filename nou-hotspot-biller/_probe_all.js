const fs = require('fs');
const http = require('http');
const src = fs.readFileSync('screenshots/fixtures/screens.ts', 'utf8');
const ports = { public: 3005, captive: 3001, customer: 3002, 'isp-admin': 3003, superadmin: 3004 };

const re = /app:\s*"([^"]+)"[^}]*?path:\s*"([^"]+)"/g;
const seen = new Set();
const targets = [];
let m;
while ((m = re.exec(src))) {
  const key = m[1] + ' ' + m[2];
  if (seen.has(key)) continue;
  seen.add(key);
  targets.push({ app: m[1], path: m[2], port: ports[m[1]] });
}

console.log('probing ' + targets.length + ' unique app+path pairs');

function probe(t) {
  return new Promise((resolve) => {
    const req = http.get(
      { host: '127.0.0.1', port: t.port, path: t.path + '?tenant=safarinet&theme=light', timeout: 10000 },
      (res) => {
        res.resume();
        res.on('end', () => resolve({ ...t, status: res.statusCode }));
      },
    );
    req.on('timeout', () => { req.destroy(); resolve({ ...t, status: 'TIMEOUT' }); });
    req.on('error', (e) => resolve({ ...t, status: 'ERR:' + (e.code || e.message) }));
  });
}

(async () => {
  const results = [];
  for (let i = 0; i < targets.length; i += 8) {
    const batch = targets.slice(i, i + 8);
    results.push(...(await Promise.all(batch.map(probe))));
  }
  const bad = results.filter((r) => r.status !== 200);
  results.filter((r) => r.status === 200).length;
  console.log('200: ' + (results.length - bad.length) + ' / ' + results.length);
  if (bad.length) {
    console.log('--- non-200 ---');
    bad.forEach((r) => console.log(`${r.app} :${r.port} ${r.path} -> ${r.status}`));
  }
})();
