# ADR 0005 — Aggregator-first payment collection

**Status:** accepted (closed decision).

## Decision

Subscriber payments are initiated through an approved aggregator that settles directly to the ISP's merchant account. Central Daraja and ISP-owned Daraja are documented alternatives.

## Consequences

N.O.U. never holds subscriber funds. Callbacks are notifications, never proof: only provider evidence advances a payment to `verified`.
