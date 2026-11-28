import { test } from "@playwright/test";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

import {
  BREAKPOINTS,
  THEMES,
  type Breakpoint,
  type Screen,
  type Theme,
  ALL_SCREENS,
  fileNameFor,
} from "../fixtures/screens";

const OUTPUT = join(process.cwd(), "screenshots", "output");
const META = join(OUTPUT, ".meta");

interface CaptureMeta {
  id: string;
  app: string;
  kind: string;
  name: string;
  path: string;
  theme: Theme;
  breakpoint: Breakpoint;
  status: number;
  file: string;
  bytes: number;
}

function applyTheme(theme: Theme): void {
  document.documentElement.setAttribute("data-theme", theme);
  document.documentElement.classList.toggle("dark", theme === "dark");
  document.documentElement.style.colorScheme = theme;
  try {
    window.localStorage.setItem("theme", theme);
    window.localStorage.setItem("nou-theme", theme);
  } catch {
    /* storage can be blocked; the attribute is authoritative */
  }
}

test.describe("D02 capture matrix", () => {
  for (const theme of THEMES) {
    for (const breakpoint of Object.keys(BREAKPOINTS) as Breakpoint[]) {
      test.describe(`${theme}/${breakpoint}`, () => {
        test.use({
          viewport: BREAKPOINTS[breakpoint],
          colorScheme: theme,
        });

        for (const screen of ALL_SCREENS) {
          test(`${screen.app} ${screen.id} ${screen.name}`, async ({ page }) => {
            const params = new URLSearchParams({ tenant: "safarinet", theme });
            if (screen.kind === "state") params.set("state", screen.id);
            const url = `http://localhost:${portFor(screen)}${screen.path}?${params.toString()}`;

            let status = 0;
            try {
              const response = await page.goto(url, {
                waitUntil: "domcontentloaded",
                timeout: 45_000,
              });
              status = response?.status() ?? 0;
            } catch {
              // Slow first paint still has server-rendered markup to capture;
              // the marker wait below decides whether the screen is usable.
              status = 0;
            }

            // Deterministically wait for the app shell to paint before capture.
            // The markup is server-rendered, so this normally resolves at once.
            await page.waitForFunction(
              () => typeof document !== "undefined" && document.querySelector("[data-screen]") !== null,
              { timeout: 20_000 },
            );

            await page
              .addStyleTag({
                content: `*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}`,
              })
              .catch(() => undefined);
            await page.evaluate(applyTheme, theme).catch(() => undefined);
            await page.waitForTimeout(250);

            const directory = join(OUTPUT, theme, breakpoint);
            mkdirSync(directory, { recursive: true });
            mkdirSync(META, { recursive: true });
            const file = join(directory, fileNameFor(screen, theme, breakpoint));

            await page.screenshot({ path: file, fullPage: false, animations: "disabled" });

            const meta: CaptureMeta = {
              id: screen.id,
              app: screen.app,
              kind: screen.kind,
              name: screen.name,
              path: screen.path,
              theme,
              breakpoint,
              status,
              file: fileNameFor(screen, theme, breakpoint),
              bytes: 0,
            };
            writeFileSync(
              join(META, `${theme}-${breakpoint}-${screen.app}-${screen.id}.json`),
              JSON.stringify(meta, null, 2),
            );

            // A non-200 route is recorded, not hidden: the gallery flags it.
            if (status >= 500) {
              test.info().annotations.push({
                type: "server-error",
                description: `${url} returned ${status}`,
              });
            }
          });
        }
      });
    }
  }
});

function portFor(screen: Screen): number {
  return {
    public: 3005,
    captive: 3001,
    customer: 3002,
    "isp-admin": 3003,
    superadmin: 3004,
  }[screen.app];
}
