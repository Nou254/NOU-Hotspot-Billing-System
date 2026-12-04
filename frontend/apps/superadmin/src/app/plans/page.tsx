/**
 * S5 — Plan catalogue.
 * Route: /plans
 * Application: superadmin
 *
 * Manage N.O.U. subscription plans offered to ISP tenants.
 */

import { serverApi, formatKes } from '@nou/ui/src/server/api';
import { AppShell } from '@/components/app-shell';
import { Badge } from '@nou/ui/src/components/badge';
import { Table, TableHead, TableBody, TableRow, TableCell, TableHeaderCell } from '@nou/ui/src/components/table';

type Plan = {
  id: string;
  code: string;
  name: string;
  monthly_fee_minor: number;
  per_subscriber_fee_minor: number;
  included_subscribers: number;
  max_subscribers: number;
  is_active: boolean;
};

type PlansResponse = {
  items: Plan[];
};

export default async function Page() {
  const plans = await serverApi<PlansResponse>('superadmin/plans');
  const items = plans?.items ?? [];

  return (
    <AppShell>
      <header className="app-shell__content-header">
        <p className="app-shell__kicker">Platform</p>
        <h1 className="app-shell__title">Plans</h1>
        <p className="app-shell__desc">
          Subscription plans offered to ISP tenants. Each tenant chooses a plan when they sign up.
        </p>
      </header>

      <div className="card">
        <Table>
          <TableHead>
            <TableRow>
              <TableHeaderCell>Code</TableHeaderCell>
              <TableHeaderCell>Name</TableHeaderCell>
              <TableHeaderCell>Monthly fee</TableHeaderCell>
              <TableHeaderCell>Per subscriber</TableHeaderCell>
              <TableHeaderCell>Included</TableHeaderCell>
              <TableHeaderCell>Max</TableHeaderCell>
              <TableHeaderCell>Status</TableHeaderCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {items.map((plan) => (
              <TableRow key={plan.id}>
                <TableCell>{plan.code}</TableCell>
                <TableCell>{plan.name}</TableCell>
                <TableCell>{formatKes(plan.monthly_fee_minor)}</TableCell>
                <TableCell>{formatKes(plan.per_subscriber_fee_minor)}</TableCell>
                <TableCell>{plan.included_subscribers.toLocaleString()}</TableCell>
                <TableCell>{plan.max_subscribers.toLocaleString()}</TableCell>
                <TableCell>
                  <Badge
                    variant={plan.is_active ? 'success' : 'warning'}
                  >
                    {plan.is_active ? 'Active' : 'Inactive'}
                  </Badge>
                </TableCell>
              </TableRow>
            ))}
            {items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} style={{ textAlign: 'center', padding: '2rem' }}>
                  No plans defined.
                </TableCell>
              </TableRow>
            ) : null}
          </TableBody>
        </Table>
      </div>
    </AppShell>
  );
}
