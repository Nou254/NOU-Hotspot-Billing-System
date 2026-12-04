/**
 * Theme preference for the platform console.
 *
 * The initial theme is applied before paint by THEME_INIT_SCRIPT. This module
 * lets a client component change and persist that choice.
 */

import { THEME_STORAGE_KEY } from "@nou/ui/src/lib/theme-init";

export type Theme = "light" | "dark";

export function currentTheme(): Theme {
  if (typeof document === "undefined") return "light";
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function applyTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme;
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    // Private modes can block storage; the in-page theme still applies.
  }
}

export function toggleTheme(): Theme {
  const next: Theme = currentTheme() === "dark" ? "light" : "dark";
  applyTheme(next);
  return next;
}
