/**
 * PaymentStatus — shared component.
 *
 * Maps the payment lifecycle to a visible label and badge tone. The label is
 * always rendered, so the state does not rely on colour.
 */

import { Badge } from '../badge';

const STATUS: Record<
  string,
  { label: string; variant: 'success' | 'warning' | 'danger' | 'info' | 'neutral' }
> = {
  succeeded: { label: 'Paid', variant: 'success' },
  paid: { label: 'Paid', variant: 'success' },
  pending: { label: 'Pending', variant: 'warning' },
  processing: { label: 'Processing', variant: 'info' },
  failed: { label: 'Failed', variant: 'danger' },
  expired: { label: 'Expired', variant: 'neutral' },
  reversed: { label: 'Reversed', variant: 'danger' },
  refunded: { label: 'Refunded', variant: 'info' },
};

export function PaymentStatus({ status }: { status: string }) {
  const item =
    STATUS[status] ?? {
      label: status.replaceAll('_', ' '),
      variant: 'neutral' as const,
    };
  return <Badge variant={item.variant}>{item.label}</Badge>;
}
