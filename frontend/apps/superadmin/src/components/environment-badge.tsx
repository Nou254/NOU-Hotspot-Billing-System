/**
 * environment-badge — application-specific component.
 *
 * Labels the deployment environment. Production is explicit; any other value is
 * rendered as-is so a staging deployment cannot be mistaken for production.
 */

import { Badge } from "@nou/ui/src/components/badge";

export function EnvironmentBadge({ environment }: { environment: string }) {
  return (
    <Badge variant={environment === "production" ? "info" : "warning"}>
      {environment === "production" ? "Production" : environment.replaceAll("_", " ")}
    </Badge>
  );
}
