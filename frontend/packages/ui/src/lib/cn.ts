/**
 * Minimal class-name joiner. Avoids a runtime dependency for a utility that is
 * one line; Tailwind conflict resolution belongs in Phase 1 if it is needed.
 */
export type ClassValue = string | false | null | undefined;

export function cn(...values: ClassValue[]): string {
  return values.filter((value): value is string => Boolean(value)).join(' ');
}
