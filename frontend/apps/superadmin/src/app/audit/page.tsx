/**
 * S6 — Audit trail.
 * Route: /audit
 * Application: superadmin
 *
 * Platform-wide audit log of all significant actions.
 */

import { serverApi } from '@nou/ui/src/server/api';
import { AppShell } from '@/components/app-shell';
import { Badge } from '@nou/ui/src/components/badge';
import { Table, TableHead, TableBody, TableRow, TableCell, TableHeaderCell } from '@nou/ui/src/components/table';

type AuditEntry = {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string;
  actor_type: string;
  created_at: string;
};

type AuditResponse = {
  items: AuditEntry[];
};

export default async function Page() {
  const audit = await serverApi<AuditResponse>('superadmin/audit');
  const items = audit?.items ?? [];

  return (
    <AppShell>
      <header className="app-shell__content-header">
        <p className="app-shell__kicker">Platform</p>
        <h1 className="app-shell__title">Audit trail</h1>
        <p className="app-shell__desc">
          Every significant action across the platform, immutable and tamper-evident.
        </p>
      </header>

      <div className="card">
        <Table>
          <TableHead>
            <TableRow>
              <TableHeaderCell>Time</TableHeaderCell>
              <TableHeaderCell>Actor</TableHeaderCell>
              <TableHeaderCell>Action</TableHeaderCell>
              <TableHeaderCell>Entity</TableHeaderCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {items.map((entry) => (
              <TableRow key={entry.id}>
                <TableCell>
                  {new Date(entry.created_at).toLocaleString('en-KE')}
                </TableCell>
                <TableCell>{entry.actor_type}</TableCell>
                <TableCell>
                  <Badge variant="info">{entry.action}</Badge>
                </TableCell>
                <TableCell>
                  {entry.entity_type}
                  <span style={{ marginLeft: 8, color: 'var(--color-text-muted)' }}>
                    {entry.entity_id.slice(0, 8)}...
                  </span>
                </TableCell>
              </TableRow>
            ))}
            {items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={4} style={{ textAlign: 'center', padding: '2rem' }}>
                  No audit entries yet.
                </TableCell>
              </TableRow>
            ) : null}
          </TableBody>
        </Table>
      </div>
    </AppShell>
  );
}
