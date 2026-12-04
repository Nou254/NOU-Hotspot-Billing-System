/**
 * enforcement-banner — application-specific component.
 *
 * The ISP console's banner for a restricted tenant, backed by the shared
 * enforcement primitive.
 */

import { EnforcementBanner as Banner } from "@nou/ui/src/components/enforcement-banner";

export function EnforcementBanner({
  stage,
  detail,
}: {
  stage: "warning" | "restricted" | "suspended" | "provisioning";
  detail?: string;
}) {
  return <Banner stage={stage} detail={detail} />;
}
