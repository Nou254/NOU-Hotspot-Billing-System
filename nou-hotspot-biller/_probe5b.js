const fs = require('fs');
const logPath = '_fullcapture.log';
const outPath = '_probe5b.out';
try {
  const log = fs.readFileSync(logPath, 'utf8');
  const lines = log.split(/\r?\n/).filter(l => l);
  const done = lines.filter(l => l.startsWith('done '));
  const errs = lines.filter(l => l.startsWith('nav-err '));
  const out = {
    logSize: fs.statSync(logPath).size,
    lines: lines.length,
    done: done.length,
    errs: errs.length,
    lastDone: done.slice(-1)[0] || null,
    lastErr: errs.slice(-1)[0] || null,
    lastLines: lines.slice(-6).join('\n'),
    errsAll: errs.slice(0, 10).join('\n'),
  };
  fs.writeFileSync(outPath, JSON.stringify(out, null, 2));
  console.log(out.done, out.errs, 'written');
} catch (e) {
  fs.writeFileSync(outPath, JSON.stringify({ error: e.message.split('\n')[0] }, null, 2));
  console.log('probe5b error', e.message.split('\n')[0]);
}
