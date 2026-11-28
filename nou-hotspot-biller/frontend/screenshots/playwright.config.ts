import { defineConfig, devices } from "@playwright/test";

/**
 * The capture run is deliberately serial-ish and deterministic: fixed
 * viewports, fixed theme, reduced motion, no animations.
 */
export default defineConfig({
  testDir: "./specs",
  outputDir: "./output/.artifacts",
  timeout: 120_000,
  expect: { timeout: 10_000 },
  // Tests live in one spec file, so `fullyParallel` is what lets the matrix
  // spread across workers instead of running 540 shots on a single worker.
  fullyParallel: true,
  workers: Number(process.env.SCREENSHOT_WORKERS ?? (process.env.CI ? 2 : 4)),
  retries: 1,
  reporter: [["list"], ["json", { outputFile: "output/results.json" }]],
  use: {
    ...devices["Desktop Chrome"],
    // Bundled Chromium with a single process: sandboxed Windows hosts kill
    // Chrome's helper processes, which leaves a normal launch hanging forever.
    channel: "chromium",
    headless: true,
    launchOptions: {
      args: [
        "--single-process",
        "--no-zygote",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--disable-crash-reporter",
      ],
    },
    ignoreHTTPSErrors: true,
    reducedMotion: "reduce",
    deviceScaleFactor: 1,
    trace: "off",
    video: "off",
  },
});
