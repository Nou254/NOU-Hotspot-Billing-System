# ADR 0002 — Two separate financial ledgers

**Status:** accepted (closed decision).

## Decision

Ledger 1 records subscriber payments to the ISP. Ledger 2 records N.O.U.'s fees, invoices, and receipts. There is no foreign key, view, or transaction that joins them.

## Consequences

Platform invoices must be reconstructable from snapshots, plan versions, and invoice rows alone. The separation is checked by schema inspection, the migration linter, and a reconstruction test.
