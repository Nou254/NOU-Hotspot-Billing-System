#!/usr/bin/env node
/**
 * Start every Next.js app with npm workspaces — no pnpm, no turbo, no make.
 *
 *   npm run dev              # all five apps, hot reload
 *   npm start                # production servers (run `npm run build` first)
 *   npm run dev -- captive   # only one workspace (name or port)
 *
 * Each child is prefixed so five interleaved logs stay readable.
 */
import { spawn } from 'node:child_process';

const APPS = [
  { pkg: '@nou/captive', port: 3001 },
  { pkg: '@nou/customer', port: 3002 },
  { pkg: '@nou/isp-admin', port: 3003 },
  { pkg: '@nou/superadmin', port: 3004 },
  { pkg: '@nou/public', port: 3005 },
];

const mode = process.argv[2] === 'start' ? 'start' : 'dev';
const filters = process.argv.slice(3).map((value) => value.replace(/^@nou\//, ''));
const selected = filters.length
  ? APPS.filter((app) => filters.includes(app.pkg.replace(/^@nou\//, '')) || filters.includes(String(app.port)))
  : APPS;

if (selected.length === 0) {
  console.error(`unknown workspace; choose from ${APPS.map((a) => a.pkg).join(', ')}`);
  process.exit(1);
}

const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';
const children = [];
let shuttingDown = false;

function prefix(app, line) {
  return `[${app.pkg.replace('@nou/', '')}:${app.port}] ${line}`;
}

function stop(code = 0) {
  if (shuttingDown) return;
  shuttingDown = true;
  for (const { child } of children) {
    if (!child.pid || child.killed) continue;
    if (process.platform === 'win32') {
      spawn('taskkill', ['/pid', String(child.pid), '/T', '/F'], { stdio: 'ignore' });
    } else {
      child.kill('SIGTERM');
    }
  }
  setTimeout(() => process.exit(code), 300);
}

for (const app of selected) {
  // `shell: true` is required for npm.cmd on Windows after the CVE-2024-27980 fix.
  const child = spawn(npm, ['run', mode, '--workspace', app.pkg], {
    stdio: ['ignore', 'pipe', 'pipe'],
    env: { ...process.env, PORT: String(app.port), FORCE_COLOR: '1' },
    shell: true,
  });
  children.push({ app, child });

  const pipe = (stream, write) => {
    stream.setEncoding('utf8');
    let buffer = '';
    stream.on('data', (chunk) => {
      buffer += chunk;
      const lines = buffer.split('\n');
      buffer = lines.pop() ?? '';
      for (const line of lines) write(prefix(app, line));
    });
  };
  pipe(child.stdout, (line) => process.stdout.write(`${line}\n`));
  pipe(child.stderr, (line) => process.stderr.write(`${line}\n`));

  child.on('exit', (code) => {
    if (!shuttingDown) {
      console.error(prefix(app, `exited with ${code}`));
      stop(code ?? 1);
    }
  });
}

console.log(`starting ${selected.length} app(s) in ${mode} mode`);
for (const app of selected) console.log(`  http://localhost:${app.port}  ${app.pkg}`);

process.on('SIGINT', () => stop(0));
process.on('SIGTERM', () => stop(0));
