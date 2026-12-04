/**
 * Pre-paint theme initialisation, shared by the three authenticated apps.
 * Server-safe: no browser APIs at module scope, so a root layout can inline it.
 * The captive portal deliberately does not import this (R11.4).
 */
export const THEME_STORAGE_KEY = 'nou-theme';

export const THEME_INIT_SCRIPT = `(function(){try{var t=localStorage.getItem('${THEME_STORAGE_KEY}');if(t!=='light'&&t!=='dark'){t='light';}document.documentElement.setAttribute('data-theme',t);}catch(e){document.documentElement.setAttribute('data-theme','light');}})();`;
