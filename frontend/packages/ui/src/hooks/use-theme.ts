'use client';

/**
 * Theme state for the three authenticated applications.
 *
 * - Persisted choice wins; otherwise the platform default is light.
 * - The inline script in the root layout applies the attribute before paint, so
 *   this hook only synchronises React state and writes changes.
 * - The captive portal never imports this hook: it has no theme JavaScript
 *   (R11.4) and follows prefers-color-scheme in CSS.
 */

import { useCallback, useEffect, useState } from 'react';

import { THEME_INIT_SCRIPT, THEME_STORAGE_KEY } from '../lib/theme-init';

export type Theme = 'light' | 'dark';

const STORAGE_KEY = THEME_STORAGE_KEY;
const THEME_EVENT = 'nou:theme';

export { THEME_INIT_SCRIPT };

export function isTheme(value: unknown): value is Theme {
  return value === 'light' || value === 'dark';
}

export function readStoredTheme(): Theme | null {
  if (typeof window === 'undefined') return null;
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return isTheme(stored) ? stored : null;
  } catch {
    return null;
  }
}

export function applyTheme(theme: Theme): void {
  document.documentElement.setAttribute('data-theme', theme);
  document.documentElement.style.colorScheme = theme;
  try {
    window.localStorage.setItem(STORAGE_KEY, theme);
  } catch {
    // Storage can be unavailable in private mode; the attribute still applies.
  }
  window.dispatchEvent(new CustomEvent<Theme>(THEME_EVENT, { detail: theme }));
}

export function useTheme(): {
  theme: Theme;
  setTheme: (theme: Theme) => void;
  toggleTheme: () => void;
} {
  const [theme, setThemeState] = useState<Theme>('light');

  useEffect(() => {
    const initial =
      readStoredTheme() ??
      (document.documentElement.getAttribute('data-theme') === 'dark'
        ? 'dark'
        : 'light');
    setThemeState(initial);

    const onThemeEvent = (event: Event): void => {
      if (event instanceof CustomEvent && isTheme(event.detail)) {
        setThemeState(event.detail);
      }
    };
    window.addEventListener(THEME_EVENT, onThemeEvent);
    return () => window.removeEventListener(THEME_EVENT, onThemeEvent);
  }, []);

  const setTheme = useCallback((next: Theme) => {
    applyTheme(next);
    setThemeState(next);
  }, []);

  const toggleTheme = useCallback(() => {
    setThemeState((current) => {
      const next: Theme = current === 'dark' ? 'light' : 'dark';
      applyTheme(next);
      return next;
    });
  }, []);

  return { theme, setTheme, toggleTheme };
}
