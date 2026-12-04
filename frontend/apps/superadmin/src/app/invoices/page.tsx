/**
 * S3 — Invoice management.
 * Route: /invoices
 * Application: superadmin
 *
 * List and manage N.O.U. platform invoices.
 */

import { serverApi, formatKes } from '@nou/ui/src/server/api';
import { AppShell } from '@/components/app-shell';
import { Badge } from '@nou/ui/src/components/badge';
import { Table, TableHead, TableBody, TableRow, TableCell, TableHeaderCell } from '@nou/ui/src/components/table';

type Invoice = {
  id: string;
  invoice_number: string;
  tenant_id: string;
  period_start: string;
  period_end: string;
  subtotal_minor: number;
  tax_minor: number;
  total_minor: number;
  amount_paid_minor: number;
  status: string;
  issued_at: string;
  due_at: string;
};

type InvoicesResponse = {
  items: Invoice[];
};

export default async function Page() {
  const invoices = await serverApi<InvoicesResponse>('superadmin/invoices');
  const items = invoices?.items ?? [];

  return (
    <AppShell>
      <header className="app-shell__content-header">
        <p className="app-shell__kicker">Platform</p>
        <h1 className="app-shell__title">Invoices</h1>
        <p className="app-shell__desc">
          Platform invoices issued to ISP tenants for N.O.U. services.
        </p>
      </header>

      <div className="card">
        <Table>
          <TableHead>
            <TableRow>
              <TableHeaderCell>Invoice</TableHeaderCell>
              <TableHeaderCell>Period</TableHeaderCell>
              <TableHeaderCell>Amount</TableHeaderCell>
              <TableHeaderCell>Paid</TableHeaderCell>
              <TableHeaderCell>Status</TableHeaderCell>
              <TableHeaderCell>Due</TableHeaderCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {items.map((inv) => (
              <TableRow key={inv.id}>
                <TableCell>{inv.invoice_number}</TableCell>
                <TableCell>
                  {new Date(inv.period_start).toLocaleDateString('en-KE')}
                  {' → '}
                  {new Date(inv.period_end).toLocaleDateString('en-KE')}
                </TableCell>
                <TableCell>{formatKes(inv.total_minor)}</TableCell>
                <TableCell>{formatKes(inv.amount_paid_minor)}</TableCell>
                <TableCell>
                  <Badge
                    variant={inv.status === 'paid' ? 'success' : inv.status === 'overdue' ? 'danger' : 'warning'}
                  >
                    {inv.status}
                  </Badge>
                </TableCell>
                <TableCell>
                  {new Date(inv.due_at).toLocaleDateString('en-KE')}
                </TableCell>
              </TableRow>
            ))}
            {items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} style={{ textAlign: 'center', padding: '2rem' }}>
                  No invoices yet.
                </TableCell>
              </TableRow>
            ) : null}
          </TableBody>
        </Table>
      </div>
    </AppShell>
  );
}
