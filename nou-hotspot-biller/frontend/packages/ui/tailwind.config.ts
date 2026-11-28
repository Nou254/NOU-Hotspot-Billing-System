import type { Config } from 'tailwindcss';

/**
 * Shared Tailwind theme.
 *
 * Every colour is a semantic CSS variable, so a component can never hard-code a
 * palette value (R2.1) and the four applications cannot drift apart (R11.2).
 * The palette is fixed: Ocean Blue light, Black/Gold dark. Tenants supply a
 * logo and trading name only (R2.2).
 */
const config: Config = {
  darkMode: ['class', '[data-theme="dark"]'],
  content: ['../../packages/ui/src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        page: 'var(--color-surface-page)',
        surface: {
          DEFAULT: 'var(--color-surface-default)',
          raised: 'var(--color-surface-raised)',
          sunken: 'var(--color-surface-sunken)',
          overlay: 'var(--color-surface-overlay)',
        },
        primary: {
          DEFAULT: 'var(--color-action-primary)',
          hover: 'var(--color-action-primary-hover)',
          active: 'var(--color-action-primary-active)',
          subtle: 'var(--color-action-primary-subtle)',
          fg: 'var(--color-action-primary-fg)',
        },
        secondary: {
          DEFAULT: 'var(--color-action-secondary)',
          hover: 'var(--color-action-secondary-hover)',
        },
        destructive: {
          DEFAULT: 'var(--color-action-destructive)',
          fg: 'var(--color-action-destructive-fg)',
        },
        disabled: {
          DEFAULT: 'var(--color-action-disabled)',
          fg: 'var(--color-action-disabled-fg)',
        },
        content: {
          DEFAULT: 'var(--color-text-primary)',
          secondary: 'var(--color-text-secondary)',
          muted: 'var(--color-text-muted)',
          inverse: 'var(--color-text-inverse)',
          link: 'var(--color-text-link)',
        },
        edge: {
          DEFAULT: 'var(--color-border-default)',
          strong: 'var(--color-border-strong)',
          focus: 'var(--color-border-focus)',
        },
        success: {
          DEFAULT: 'var(--color-status-success)',
          soft: 'var(--color-status-success-soft)',
        },
        warning: {
          DEFAULT: 'var(--color-status-warning)',
          soft: 'var(--color-status-warning-soft)',
        },
        danger: {
          DEFAULT: 'var(--color-status-danger)',
          soft: 'var(--color-status-danger-soft)',
        },
        info: {
          DEFAULT: 'var(--color-status-info)',
          soft: 'var(--color-status-info-soft)',
        },
      },
      fontFamily: {
        sans: 'var(--font-sans)',
        mono: 'var(--font-mono)',
      },
      fontSize: {
        xs: ['var(--font-size-xs)', { lineHeight: 'var(--line-height-base)' }],
        sm: ['var(--font-size-sm)', { lineHeight: 'var(--line-height-base)' }],
        base: ['var(--font-size-base)', { lineHeight: 'var(--line-height-base)' }],
        md: ['var(--font-size-md)', { lineHeight: 'var(--line-height-base)' }],
        lg: ['var(--font-size-lg)', { lineHeight: 'var(--line-height-snug)' }],
        xl: ['var(--font-size-xl)', { lineHeight: 'var(--line-height-snug)' }],
        '2xl': ['var(--font-size-2xl)', { lineHeight: 'var(--line-height-tight)' }],
        '3xl': ['var(--font-size-3xl)', { lineHeight: 'var(--line-height-tight)' }],
      },
      fontWeight: {
        regular: 'var(--font-weight-regular)',
        medium: 'var(--font-weight-medium)',
        semibold: 'var(--font-weight-semibold)',
        bold: 'var(--font-weight-bold)',
      },
      letterSpacing: {
        caps: 'var(--letter-spacing-caps)',
      },
      spacing: {
        control: 'var(--size-control)',
        'control-sm': 'var(--size-control-sm)',
        'control-lg': 'var(--size-control-lg)',
        gutter: 'var(--gutter-page)',
        sidebar: 'var(--sidebar-width)',
        topbar: 'var(--topbar-height)',
      },
      maxWidth: {
        page: 'var(--container-page)',
        narrow: 'var(--container-narrow)',
        prose: 'var(--container-prose)',
      },
      borderRadius: {
        xs: 'var(--radius-xs)',
        sm: 'var(--radius-sm)',
        md: 'var(--radius-md)',
        lg: 'var(--radius-lg)',
        xl: 'var(--radius-xl)',
      },
      boxShadow: {
        xs: 'var(--shadow-xs)',
        sm: 'var(--shadow-sm)',
        md: 'var(--shadow-md)',
        lg: 'var(--shadow-lg)',
        focus: 'var(--shadow-focus)',
        inset: 'var(--shadow-inset)',
      },
      transitionTimingFunction: {
        standard: 'var(--ease-standard)',
      },
      transitionDuration: {
        fast: 'var(--duration-fast)',
        base: 'var(--duration-base)',
        slow: 'var(--duration-slow)',
      },
      ringColor: {
        DEFAULT: 'var(--color-focus-ring)',
      },
      ringOffsetColor: {
        DEFAULT: 'var(--color-surface-page)',
      },
    },
  },
  plugins: [],
};

export default config;
