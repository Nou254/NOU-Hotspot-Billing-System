/**
 * router-detail-tabs — application-specific component.
 *
 * Navigation between the router overview and its live sessions. Links are real
 * hrefs so the browser Back button and deep links work.
 */

export function RouterDetailTabs({ routerId, active }: { routerId: string; active: "overview" | "sessions" }) {
  return (
    <nav className="tabs__list" aria-label="Router sections">
      <a className="tabs__tab" aria-current={active === "overview" ? "page" : undefined} href={`/routers/${routerId}`}>Overview</a>
      <a className="tabs__tab" aria-current={active === "sessions" ? "page" : undefined} href={`/routers/${routerId}/sessions`}>Live sessions</a>
    </nav>
  );
}
