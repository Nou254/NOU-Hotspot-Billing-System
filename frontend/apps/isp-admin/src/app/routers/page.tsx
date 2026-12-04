/** I3 — Router list
 * Route: /routers
 * Application: isp-admin
 * Specification: docs/screens/screen-inventory.md
 */

import { formatNairobi, serverApi } from "@nou/ui/src/server/api";
import { Badge } from '@nou/ui/src/components/badge';
import { Table, TableHead, TableBody, TableRow, TableCell, TableHeaderCell } from '@nou/ui/src/components/table';

type Router = {
  id: string;
  name: string;
  serial_number: string;
  model: string;
  status: string;
  firmware_version: string;
  last_seen_at: string | null;
  enrolled_at: string;
  site_name: string | null;
};

type RoutersResponse = {
  items: Router[];
};

export default async function Page() {
  const routers = await serverApi<RoutersResponse>('isp/routers?limit=100');
  const items = routers?.items ?? [];

  return (
    <main data-screen="I3">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Routers</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Infrastructure</p>
          <h1 className="app-shell__title">Routers</h1>
          <p className="app-shell__desc">
            Manage MikroTik and RADIUS routers provisioned for this ISP.
          </p>
        </header>

        {items.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">◎</span>
            <p className="empty-state__title">No routers enrolled</p>
            <p className="empty-state__detail">
              Routers appear here after they are enrolled through the setup
              checklist.
            </p>
            <a className="empty-state__action btn btn--primary" href="/onboarding">
              Start onboarding
            </a>
          </div>
        ) : (
          <div className="card">
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Name</TableHeaderCell>
                  <TableHeaderCell>Serial</TableHeaderCell>
                  <TableHeaderCell>Model</TableHeaderCell>
                  <TableHeaderCell>Status</TableHeaderCell>
                  <TableHeaderCell>Firmware</TableHeaderCell>
                  <TableHeaderCell>Last seen</TableHeaderCell>
                  <TableHeaderCell>Site</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {items.map((router) => (
                  <TableRow key={router.id}>
                    <TableCell>
                      <strong>{router.name}</strong>
                    </TableCell>
                    <TableCell>{router.serial_number}</TableCell>
                    <TableCell>{router.model}</TableCell>
                    <TableCell>
                      <Badge
                        variant={router.status === 'online' ? 'success' : router.status === 'offline' ? 'danger' : 'warning'}
                      >
                        {router.status}
                      </Badge>
                    </TableCell>
                    <TableCell className="mono">{router.firmware_version}</TableCell>
                    <TableCell>
                      {formatNairobi(router.last_seen_at)}
                    </TableCell>
                    <TableCell>{router.site_name ?? '—'}</TableCell>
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

