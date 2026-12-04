/**
 * S2 — Tenant management.
 * Route: /tenants
 * Application: superadmin
 *
 * List, search and manage N.O.U. platform tenants.
 */

import { serverApi, formatKes } from '@nou/ui/src/server/api';
import { AppShell } from '@/components/app-shell';
import { Badge } from '@nou/ui/src/components/badge';
import { Table, TableHead, TableBody, TableRow, TableCell, TableHeaderCell } from '@nou/ui/src/components/table';

type Tenant = {
  id: string;
  subdomain: string;
  name: string;
  status: string;
  contact_email: string;
  plan_name: string | null;
  created_at: string;
};

type TenantsResponse = {
  items: Tenant[];
};

export default async function Page() {
  const tenants = await serverApi<TenantsResponse>('superadmin/tenants');
  const items = tenants?.items ?? [];

  return (
    <AppShell>
      <header className="app-shell__content-header">
        <p className="app-shell__kicker">Platform</p>
        <h1 className="app-shell__title">Tenants</h1>
        <p className="app-shell__desc">
          All ISP accounts on the N.O.U. platform. Manage status, view billing and audit activity.
        </p>
      </header>

      <div className="card">
        <Table>
          <TableHead>
            <TableRow>
              <TableHeaderCell>Tenant</TableHeaderCell>
              <TableHeaderCell>Status</TableHeaderCell>
              <TableHeaderCell>Plan</TableHeaderCell>
              <TableHeaderCell>Contact</TableHeaderCell>
              <TableHeaderCell>Created</TableHeaderCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {items.map((tenant) => (
              <TableRow key={tenant.id}>
                <TableCell>
                  <strong>{tenant.name}</strong>
                  <span style={{ marginLeft: 8, color: 'var(--color-text-muted)' }}>@{tenant.subdomain}</span>
                </TableCell>
                <TableCell>
                  <Badge
                    variant={tenant.status === 'active' ? 'success' : 'warning'}
                  >
                    {tenant.status}
                  </Badge>
                </TableCell>
                <TableCell>{tenant.plan_name ?? '—'}</TableCell>
                <TableCell>{tenant.contact_email}</TableCell>
                <TableCell>
                  {new Date(tenant.created_at).toLocaleDateString('en-KE')}
                </TableCell>
              </TableRow>
            ))}
            {items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} style={{ textAlign: 'center', padding: '2rem' }}>
                  No tenants yet.
                </TableCell>
              </TableRow>
            ) : null}
          </TableBody>
        </Table>
      </div>
    </AppShell>
  );
}
