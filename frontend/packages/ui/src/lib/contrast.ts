/**
 * WCAG contrast maths used by the CI contrast gate (R4.5) and component tests.
 * Pure functions, no DOM: they run in Node and in the browser.
 */

export type Rgb = readonly [number, number, number];

export function parseHex(value: string): Rgb {
  const hex = value.trim().replace(/^#/, '');
  const expanded =
    hex.length === 3
      ? hex
          .split('')
          .map((character) => character + character)
          .join('')
      : hex;
  if (!/^[0-9a-fA-F]{6}$/.test(expanded)) {
    throw new Error(`Not a six-digit hex colour: ${value}`);
  }
  return [
    Number.parseInt(expanded.slice(0, 2), 16),
    Number.parseInt(expanded.slice(2, 4), 16),
    Number.parseInt(expanded.slice(4, 6), 16),
  ];
}

function channelLuminance(channel: number): number {
  const srgb = channel / 255;
  return srgb <= 0.03928 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
}

export function relativeLuminance(colour: Rgb | string): number {
  const [red, green, blue] =
    typeof colour === 'string' ? parseHex(colour) : colour;
  return (
    0.2126 * channelLuminance(red) +
    0.7152 * channelLuminance(green) +
    0.0722 * channelLuminance(blue)
  );
}

export function contrastRatio(
  foreground: Rgb | string,
  background: Rgb | string,
): number {
  const lighter = Math.max(
    relativeLuminance(foreground),
    relativeLuminance(background),
  );
  const darker = Math.min(
    relativeLuminance(foreground),
    relativeLuminance(background),
  );
  return (lighter + 0.05) / (darker + 0.05);
}

export function meetsWcagAa(
  foreground: Rgb | string,
  background: Rgb | string,
  options: { largeText?: boolean } = {},
): boolean {
  const threshold = options.largeText ? 3 : 4.5;
  return contrastRatio(foreground, background) >= threshold;
}
