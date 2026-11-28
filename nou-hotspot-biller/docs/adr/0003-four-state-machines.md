# ADR 0003 — Four independent state machines

**Status:** accepted (closed decision).

## Decision

Tenant enforcement, subscriber lifecycle, payment lifecycle, and provisioning lifecycle each own their transitions, guards, and audit trail. Cross-machine effects travel only through events and queries.

## Consequences

Enforcement never mutates subscriber entitlements. A payment can be verified while provisioning is failed. Queued provisioning commands survive enforcement transitions.
