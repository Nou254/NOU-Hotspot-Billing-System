/**
 * Alpha helpers for the handful of places that need translucency (overlays,
 * focus rings). Colours live in CSS tokens; this only converts a palette value
 * for canvas/chart use, never for component styles.
 */

export function hexToRgba(hex: string, alpha: number): string {
  if (!Number.isFinite(alpha) || alpha < 0 || alpha > 1) {
    throw new RangeError('alpha must be between 0 and 1');
  }
  const normalised = hex.trim().replace(/^#/, '');
  const expanded =
    normalised.length === 3
      ? normalised
          .split('')
          .map((character) => character + character)
          .join('')
      : normalised;
  if (!/^[0-9a-fA-F]{6}$/.test(expanded)) {
    throw new Error(`Not a six-digit hex colour: ${hex}`);
  }
  const red = Number.parseInt(expanded.slice(0, 2), 16);
  const green = Number.parseInt(expanded.slice(2, 4), 16);
  const blue = Number.parseInt(expanded.slice(4, 6), 16);
  return `rgba(${red}, ${green}, ${blue}, ${alpha})`;
}

export function withOpacity(token: string, alpha: number): string {
  return `color-mix(in srgb, ${token} ${Math.round(alpha * 100)}%, transparent)`;
}
