# ADR 0004 — Agent-first hotspot provisioning

**Status:** accepted (closed decision).

## Decision

Phase 1 provisions MikroTik hotspot subscribers through an on-router RouterOS agent over a WireGuard tunnel and an authoritative PostgreSQL command queue. PPPoE and RADIUS are adapter stubs.

## Consequences

No inbound management ports on routers. Commands are idempotent on `command_id`, retried with a declared policy, and dead-lettered after exhaustion.
