const fs = require('fs');
const root = 'screenshots/output';
const tiers = ['light/desktop','light/mobile','dark/desktop','dark/mobile'];
let total = 0;
const out = [];
tiers.forEach(t => {
  try {
    const n = fs.readdirSync(root + '/' + t).filter(f => f.endsWith('.png')).length;
    out.push(t + ': ' + n);
    total += n;
  } catch (e) { out.push(t + ': MISSING'); }
});
out.push('total=' + total);
fs.writeFileSync('_probe6c.out', out.join('\n'));
console.log(out.join('\n'));
