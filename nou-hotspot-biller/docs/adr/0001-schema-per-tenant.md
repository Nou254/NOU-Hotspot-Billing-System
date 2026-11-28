# ADR 0001 — Schema-per-tenant isolation

**Status:** accepted (closed decision).

## Decision

Each tenant owns a PostgreSQL schema named `tenant_<uuid-without-hyphens>`. The session factory sets `search_path` and role per transaction; application code cannot cross tenants even if it forgets a filter.

## Consequences

Operational cost: every migration must run across all tenant schemas. Accepted in exchange for a structural, database-enforced boundary. Verified by the two-tenant isolation suite on every commit.
