/** I5 — Package catalogue
 * Route: /packages
 * Application: isp-admin
 * Specification: docs/screens/screen-inventory.md
 */

import { serverApi, formatKes } from "@nou/ui/src/server/api";
import { Badge } from '@nou/ui/src/components/badge';
import { Table, TableHead, TableBody, TableRow, TableCell, TableHeaderCell } from '@nou/ui/src/components/table';

type Package = {
  id: string;
  code: string;
  name: string;
  description: string | null;
  price_minor: number;
  billing_period_months: number;
  speed_down_kbps: number;
  speed_up_kbps: number;
  data_cap_mb: number | null;
  device_limit: number;
  grace_hours: number;
  is_active: boolean;
};

type PackagesResponse = {
  items: Package[];
};

export default async function Page() {
  const packages = await serverApi<PackagesResponse>('isp/packages?limit=100');
  const items = packages?.items ?? [];

  return (
    <main data-screen="I5">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Packages</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Catalogue</p>
          <h1 className="app-shell__title">Packages</h1>
          <p className="app-shell__desc">
            Hotspot packages offered to subscribers. Prices in Kenya Shillings.
          </p>
        </header>

        {items.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">◎</span>
            <p className="empty-state__title">No packages yet</p>
            <p className="empty-state__detail">
              Create your first package to start selling to subscribers.
            </p>
            <a className="empty-state__action btn btn--primary" href="/packages/new">
              Create package
            </a>
          </div>
        ) : (
          <div className="card">
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Code</TableHeaderCell>
                  <TableHeaderCell>Name</TableHeaderCell>
                  <TableHeaderCell>Price</TableHeaderCell>
                  <TableHeaderCell>Period</TableHeaderCell>
                  <TableHeaderCell>Speed</TableHeaderCell>
                  <TableHeaderCell>Data cap</TableHeaderCell>
                  <TableHeaderCell>Devices</TableHeaderCell>
                  <TableHeaderCell>Grace</TableHeaderCell>
                  <TableHeaderCell>Status</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {items.map((pkg) => (
                  <TableRow key={pkg.id}>
                    <TableCell className="mono">{pkg.code}</TableCell>
                    <TableCell>{pkg.name}</TableCell>
                    <TableCell className="mono">{formatKes(pkg.price_minor)}</TableCell>
                    <TableCell>
                      {pkg.billing_period_months === 1 ? 'Monthly' :
                       pkg.billing_period_months === 3 ? 'Quarterly' :
                       pkg.billing_period_months === 12 ? 'Annual' :
                       `${pkg.billing_period_months} months`}
                    </TableCell>
                    <TableCell>
                      {(pkg.speed_down_kbps / 1000).toFixed(0)} Mbps ↓
                      {pkg.speed_up_kbps ? `, ${(pkg.speed_up_kbps / 1000).toFixed(0)} Mbps ↑` : ''}
                    </TableCell>
                    <TableCell>
                      {pkg.data_cap_mb ? `${(pkg.data_cap_mb / 1000).toFixed(0)} GB` : 'Unlimited'}
                    </TableCell>
                    <TableCell>{pkg.device_limit}</TableCell>
                    <TableCell>{pkg.grace_hours}h</TableCell>
                    <TableCell>
                      <Badge
                        variant={pkg.is_active ? 'success' : 'warning'}
                      >
                        {pkg.is_active ? 'Active' : 'Inactive'}
                      </Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </div>
    </main>
  );
}

