# ADR 0007 — KES only, integer minor units

**Status:** accepted (closed decision).

## Decision

Every amount is a BIGINT of KES cents. There is no currency column (the Ledger 1 `currency` column is constrained to `'KES'`).

## Consequences

No FX, no rounding ambiguity, no floating point in financial paths. Formatting happens only at the presentation layer.
