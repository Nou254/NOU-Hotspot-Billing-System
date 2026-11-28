/**
 * Icon — shared component.
 * Specification: frontend.txt R5.1, R5.2, R6.5, R10.1.
 *
 * The platform renders state icons as inline SVG rather than emoji or text
 * glyphs, so the mark inherits `currentColor` from the surrounding token,
 * scales with the local `font-size`, and is never announced by assistive
 * technology. Every icon is decorative: the adjacent text carries the meaning
 * (R6.5 — colour is never the only signal).
 */

export type IconName =
  | 'clock'
  | 'warning'
  | 'paused'
  | 'mail'
  | 'check'
  | 'info'
  | 'shield'
  | 'chevron-left'
  | 'chevron-right';


export type IconProps = {
  name: IconName;
  /** Rendered size. Defaults to `1em` so the mark follows the local type scale. */
  size?: number | string;
  className?: string;
  /** Set only when the icon is the sole carrier of meaning. */
  title?: string;
};

const PATHS: Record<IconName, ReadonlyArray<string>> = {
  // Clock face — the pending and in-progress states.
  clock: ['M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z', 'M12 7.5V12l3 1.75'],
  // Triangle with a stem — warning and attention states.
  warning: [
    'M10.3 4.3 2.9 17a2 2 0 0 0 1.7 3h14.8a2 2 0 0 0 1.7-3L13.7 4.3a2 2 0 0 0-3.4 0Z',
    'M12 9v4',
    'M12 16.5h.01',
  ],
  // Two bars — the paused and suspended states.
  paused: ['M9 5v14', 'M15 5v14'],
  // Envelope — support and contact affordances.
  mail: ['M3 6.5h18v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-11Z', 'm3.5 7.5 8.5 6 8.5-6'],
  // Tick — confirmed and verified states.
  check: ['M20 6.5 9.5 17 4 11.5'],
  // Circle with a stem — informational states.
  info: ['M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z', 'M12 11v6', 'M12 7.5h.01'],
  // Shield — security and isolation affordances.
  shield: ['M12 21s7-3.2 7-9V5.8L12 3 5 5.8V12c0 5.8 7 9 7 9Z', 'm9 12 2.2 2.2L15.5 10'],
  // Chevrons — carousel and disclosure controls. Drawn, never typed.
  'chevron-left': ['m14.5 5-7 7 7 7'],
  'chevron-right': ['m9.5 5 7 7-7 7'],
};

export function Icon({ name, size = '1em', className, title }: IconProps) {
  const paths = PATHS[name];
  const decorative = !title;

  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      role={decorative ? undefined : 'img'}
      aria-hidden={decorative ? 'true' : undefined}
      aria-label={decorative ? undefined : title}
      focusable="false"
      style={{ display: 'inline-block', verticalAlign: '-0.125em', flexShrink: 0 }}
    >
      {decorative ? null : <title>{title}</title>}
      {paths.map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  );
}
