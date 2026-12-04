/**
 * state-banner — application-specific component.
 *
 * The portal's subscription state banner, backed by the shared primitive.
 */

import {
  SubscriptionBanner,
  type SubscriptionState,
} from "@nou/ui/src/components/subscription-banner";

export function StateBanner({
  state,
  detail,
}: {
  state: SubscriptionState;
  detail?: string;
}) {
  return <SubscriptionBanner state={state} detail={detail} />;
}
