/**
 * ThemeToggle — shared component.
 *
 * Switches between the stored light and dark themes, persists the choice and
 * announces the new state. The button label describes the action it performs.
 */

'use client';

import { useEffect, useState } from 'react';
import { THEME_STORAGE_KEY } from '../../lib/theme-init';

export function ThemeToggle() {
  const [theme, setTheme] = useState<'light' | 'dark'>('light');

  useEffect(() => {
    const current = document.documentElement.dataset.theme;
    setTheme(current === 'dark' ? 'dark' : 'light');
  }, []);

  const next = theme === 'dark' ? 'light' : 'dark';
  return (
    <button
      type="button"
      className="btn btn--ghost btn--sm"
      aria-label={`Use ${next} theme`}
      onClick={() => {
        document.documentElement.dataset.theme = next;
        try {
          window.localStorage.setItem(THEME_STORAGE_KEY, next);
        } catch {
          // Storage can be unavailable in private modes; the theme still applies.
        }
        setTheme(next);
      }}
    >
      {theme === 'dark' ? 'Light theme' : 'Dark theme'}
    </button>
  );
}
