#!/usr/bin/env node
/**
 * Capture every D02 screen in both themes at both breakpoints.
 *
 *   node screenshots/capture.mjs
 *
 * Requires the five frontends on 3001–3005 (`make dev`). Fails loudly when a
 * server is down rather than producing 540 blank images.
 */
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import net from "node:net";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, "..");
const PORTS = {
  [process.env.SCREENSHOT_PORT_CAPTIVE ?? 3001]: "captive",
  [process.env.SCREENSHOT_PORT_CUSTOMER ?? 3002]: "customer",
  [process.env.SCREENSHOT_PORT_ISP_ADMIN ?? 3003]: "isp-admin",
  [process.env.SCREENSHOT_PORT_SUPERADMIN ?? 3004]: "superadmin",
  [process.env.SCREENSHOT_PORT_PUBLIC ?? 3005]: "public",
};

function listening(port) {
  return new Promise((resolve) => {
    const socket = net.connect({ host: "127.0.0.1", port }, () => {
      socket.end();
      resolve(true);
    });
    socket.on("error", () => resolve(false));
    socket.setTimeout(800, () => {
      socket.destroy();
      resolve(false);
    });
  });
}

async function main() {
  const down = [];
  for (const [port, name] of Object.entries(PORTS)) {
    if (!(await listening(Number(port)))) down.push(`${name} (:${port})`);
  }
  if (down.length) {
    console.error(`frontends not running: ${down.join(", ")}`);
    console.error("start them with `make dev`, then rerun `make screenshots`");
    process.exit(2);
  }

  const config = join(HERE, "playwright.config.ts");
  if (!existsSync(config)) {
    console.error("playwright config missing");
    process.exit(2);
  }

  // A relative --config keeps Playwright's loader away from absolute paths:
  // its Windows transform hook mis-parses a path containing a space.
  const run = spawnSync(
    process.platform === "win32" ? "npx.cmd" : "npx",
    ["playwright", "test", "--config", "screenshots/playwright.config.ts"],
    { cwd: ROOT, stdio: "inherit", shell: process.platform === "win32" },
  );
  if (run.status !== 0) {
    console.error("playwright capture failed");
    process.exit(run.status ?? 1);
  }

  const gallery = spawnSync(process.execPath, [join(HERE, "scripts", "build-gallery.mjs")], {
    cwd: ROOT,
    stdio: "inherit",
  });
  process.exit(gallery.status ?? 1);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
