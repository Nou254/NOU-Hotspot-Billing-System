/**
 * tenant-detail-tabs — application-specific component.
 *
 * Navigation for a tenant's platform records.
 */

export function TenantDetailTabs({ tenantId, active }: { tenantId: string; active: "overview" | "invoices" | "revenue" }) {
  return (
    <nav className="tabs__list" aria-label="Tenant sections">
      {[
        ["overview", `/tenants/${tenantId}`],
        ["invoices", `/invoices?tenant=${tenantId}`],
        ["revenue", `/tenants/${tenantId}?tab=revenue`],
      ].map(([key, href]) => (
        <a className="tabs__tab" key={key} href={href} aria-current={active === key ? "page" : undefined}>
          {key}
        </a>
      ))}
    </nav>
  );
}
