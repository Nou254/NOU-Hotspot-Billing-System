const ports = [3001, 3002, 3003, 3004, 3005, 8000];
const deadline = Date.now() + 200_000;
const pending = new Set(ports);
const ok = {};
while (pending.size && Date.now() < deadline) {
  await Promise.all([...pending].map(async (p) => {
    try {
      const r = await fetch(`http://127.0.0.1:${p}/`, { signal: AbortSignal.timeout(8000) });
      ok[p] = r.status;
      pending.delete(p);
    } catch {}
  }));
  if (pending.size) await new Promise((r) => setTimeout(r, 3000));
}
console.log(JSON.stringify(ok), "pending:", [...pending].join(","));
