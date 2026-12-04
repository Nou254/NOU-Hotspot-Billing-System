/**
 * usage-bar — application-specific component.
 *
 * Usage against the package cap, using the shared progress primitive.
 */

import { ProgressBar } from "@nou/ui/src/components/progress-bar";

export function UsageBar({ usedMb, capMb }: { usedMb: number; capMb: number | null }) {
  if (!capMb) return null;
  const percent = Math.round((usedMb / capMb) * 100);
  return (
    <ProgressBar
      label={`${(usedMb / 1000).toFixed(1)} GB of ${(capMb / 1000).toFixed(0)} GB`}
      value={usedMb}
      max={capMb}
      tone={percent > 90 ? "danger" : percent > 75 ? "warning" : "default"}
    />
  );
}
