const fs = require('fs');
const f = 'backend/src/nou/services/payments.py';
const t = fs.readFileSync(f, 'utf8');
const marker = '    if payment["status"] == "succeeded":';
const i = t.indexOf(marker);
if (i < 0) {
  console.log('MARKER MISSING');
  process.exit(1);
}
const head = t.slice(0, i);
const tail = [
  '    # One implementation of "what a verified event means" is shared with the',
  '    # verification sweep, so a webhook and a polled confirmation cannot diverge.',
  '    from nou.services.payment.callback import apply_trusted_event',
  '',
  '    return await apply_trusted_event(',
  '        session,',
  '        tenant_id=tenant_id,',
  '        payment=payment,',
  '        status=event.status.value,',
  '        amount_minor=event.amount_minor,',
  '        raw=event.raw,',
  '    )',
  '',
].join('\n');
fs.writeFileSync(f, head + tail, 'utf8');
console.log('patched', f);
