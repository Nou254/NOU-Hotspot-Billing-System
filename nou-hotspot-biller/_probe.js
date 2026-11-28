const http = require('http');
const paths = process.argv.slice(2);
const ports = [3001, 3002, 3003, 3004, 3005];
const urls = [];
for (const p of ports) for (const path of paths) urls.push({ p, path });

let done = 0;
const results = [];
urls.forEach(({ p, path }, i) => {
  const req = http.get({ host: '127.0.0.1', port: p, path, timeout: 8000 }, (res) => {
    let body = '';
    res.on('data', (d) => { if (body.length < 400) body += d; });
    res.on('end', () => {
      results[i] = `${p} ${path} -> ${res.statusCode} ${(res.headers['content-type'] || '').split(';')[0]} len=${res.headers['content-length'] || '?'}`;
      finish();
    });
  });
  req.on('timeout', () => { req.destroy(); results[i] = `${p} ${path} -> TIMEOUT`; finish(); });
  req.on('error', (e) => { results[i] = `${p} ${path} -> ERR ${e.code || e.message}`; finish(); });
});

let finished = false;
function finish() {
  done++;
  if (done === urls.length && !finished) {
    finished = true;
    results.forEach((r) => console.log(r));
  }
}
