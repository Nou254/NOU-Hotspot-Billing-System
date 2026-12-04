/**
 * subscriber-detail-tabs — application-specific component.
 *
 * Navigation between a subscriber's overview and session history.
 */

export function SubscriberDetailTabs({ subscriberId, active }: { subscriberId: string; active: "overview" | "sessions" }) {
  return (
    <nav className="tabs__list" aria-label="Subscriber sections">
      <a className="tabs__tab" aria-current={active === "overview" ? "page" : undefined} href={`/subscribers/${subscriberId}`}>Overview</a>
      <a className="tabs__tab" aria-current={active === "sessions" ? "page" : undefined} href={`/subscribers/${subscriberId}/sessions`}>Sessions</a>
    </nav>
  );
}
